from collections.abc import Generator
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import JWT_SECRET
from app.core.dependencies import get_db
from app.core.security import create_access_token
from app.main import app
from app.models.hackathon import Hackathon
from app.models.user import User


@pytest.fixture
def admin_client() -> Generator:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    User.__table__.create(bind=engine)
    Hackathon.__table__.create(bind=engine)

    session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    def override_db():
        with session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_db

    try:
        with TestClient(app) as client:
            yield client, session_factory
    finally:
        app.dependency_overrides.pop(get_db, None)
        Hackathon.__table__.drop(bind=engine)
        User.__table__.drop(bind=engine)
        engine.dispose()


def make_user(*, is_admin: bool) -> User:
    now = datetime.now(UTC)

    return User(
        id=uuid4(),
        email=f"{uuid4()}@example.com",
        password_hash="unused-in-this-test",
        is_active=True,
        is_admin=is_admin,
        created_at=now,
        updated_at=now,
    )


def add_user_and_get_token(
    session_factory: sessionmaker,
    *,
    is_admin: bool,
) -> str:
    user = make_user(is_admin=is_admin)
    user_id = user.id

    with session_factory() as db:
        db.add(user)
        db.commit()

    return create_access_token(
        subject=str(user_id),
        secret_key=JWT_SECRET,
        expires_minutes=30,
    )


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def create_payload() -> dict:
    return {
        "title": "Student AI Hackathon",
        "description": "Build a useful AI application.",
        "platform": "manual",
        "source_url": "https://example.com/hackathon-source",
        "application_url": "https://example.com/apply",
        "mode": "online",
    }


def create_draft(client: TestClient, token: str) -> str:
    response = client.post(
        "/api/v1/hackathons",
        json=create_payload(),
        headers=auth_headers(token),
    )

    assert response.status_code == 201, response.text
    assert response.json()["status"] == "draft"

    return response.json()["id"]


def test_create_hackathon_without_token_is_rejected(admin_client):
    client, _ = admin_client

    response = client.post(
        "/api/v1/hackathons",
        json=create_payload(),
    )

    assert response.status_code in {401, 403}


def test_regular_user_cannot_create_hackathon(admin_client):
    client, session_factory = admin_client
    token = add_user_and_get_token(
        session_factory,
        is_admin=False,
    )

    response = client.post(
        "/api/v1/hackathons",
        json=create_payload(),
        headers=auth_headers(token),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Administrator privileges required."
    )


def test_admin_can_create_draft(admin_client):
    client, session_factory = admin_client
    token = add_user_and_get_token(
        session_factory,
        is_admin=True,
    )

    response = client.post(
        "/api/v1/hackathons",
        json=create_payload(),
        headers=auth_headers(token),
    )

    assert response.status_code == 201, response.text
    assert response.json()["status"] == "draft"
    assert response.json()["created_by"] is not None


def test_admin_cannot_create_published_hackathon(admin_client):
    client, session_factory = admin_client
    token = add_user_and_get_token(
        session_factory,
        is_admin=True,
    )

    payload = create_payload()
    payload["status"] = "published"

    response = client.post(
        "/api/v1/hackathons",
        json=payload,
        headers=auth_headers(token),
    )

    assert response.status_code == 422


def test_admin_can_delete_hackathon(admin_client):
    client, session_factory = admin_client
    token = add_user_and_get_token(
        session_factory,
        is_admin=True,
    )
    hackathon_id = create_draft(client, token)

    response = client.delete(
        f"/api/v1/hackathons/{hackathon_id}",
        headers=auth_headers(token),
    )

    assert response.status_code == 204

    with session_factory() as db:
        assert db.get(Hackathon, UUID(hackathon_id)) is None


def test_admin_can_update_hackathon(admin_client):
    client, session_factory = admin_client
    token = add_user_and_get_token(
        session_factory,
        is_admin=True,
    )
    hackathon_id = create_draft(client, token)

    response = client.patch(
        f"/api/v1/hackathons/{hackathon_id}",
        json={"title": "Updated AI Hackathon"},
        headers=auth_headers(token),
    )

    assert response.status_code == 200, response.text
    assert response.json()["title"] == "Updated AI Hackathon"


def test_admin_can_publish_draft(admin_client):
    client, session_factory = admin_client
    token = add_user_and_get_token(
        session_factory,
        is_admin=True,
    )
    hackathon_id = create_draft(client, token)

    response = client.patch(
        f"/api/v1/hackathons/{hackathon_id}/publish",
        headers=auth_headers(token),
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "published"


def test_admin_cannot_publish_archived_hackathon(admin_client):
    client, session_factory = admin_client
    token = add_user_and_get_token(
        session_factory,
        is_admin=True,
    )
    hackathon_id = create_draft(client, token)

    archive_response = client.patch(
        f"/api/v1/hackathons/{hackathon_id}/archive",
        headers=auth_headers(token),
    )
    assert archive_response.status_code == 200

    response = client.patch(
        f"/api/v1/hackathons/{hackathon_id}/publish",
        headers=auth_headers(token),
    )

    assert response.status_code == 409


def test_admin_can_archive_hackathon(admin_client):
    client, session_factory = admin_client
    token = add_user_and_get_token(
        session_factory,
        is_admin=True,
    )
    hackathon_id = create_draft(client, token)

    response = client.patch(
        f"/api/v1/hackathons/{hackathon_id}/archive",
        headers=auth_headers(token),
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "archived"


def test_regular_user_cannot_publish_hackathon(admin_client):
    client, session_factory = admin_client

    admin_token = add_user_and_get_token(
        session_factory,
        is_admin=True,
    )
    regular_token = add_user_and_get_token(
        session_factory,
        is_admin=False,
    )
    hackathon_id = create_draft(client, admin_token)

    response = client.patch(
        f"/api/v1/hackathons/{hackathon_id}/publish",
        headers=auth_headers(regular_token),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Administrator privileges required."
    )


def test_admin_cannot_update_status_directly(admin_client):
    client, session_factory = admin_client
    token = add_user_and_get_token(
        session_factory,
        is_admin=True,
    )
    hackathon_id = create_draft(client, token)

    response = client.patch(
        f"/api/v1/hackathons/{hackathon_id}",
        json={"status": "published"},
        headers=auth_headers(token),
    )

    assert response.status_code == 422
    assert "publish or archive endpoint" in response.text


def test_admin_cannot_set_event_end_before_start(admin_client):
    client, session_factory = admin_client
    token = add_user_and_get_token(
        session_factory,
        is_admin=True,
    )
    hackathon_id = create_draft(client, token)

    response = client.patch(
        f"/api/v1/hackathons/{hackathon_id}",
        json={
            "event_start": "2026-11-20T10:00:00Z",
            "event_end": "2026-11-15T10:00:00Z",
        },
        headers=auth_headers(token),
    )

    assert response.status_code == 422
    assert "Event end cannot be before event start." in response.text


def test_admin_cannot_make_existing_event_dates_invalid(admin_client):
    client, session_factory = admin_client
    token = add_user_and_get_token(
        session_factory,
        is_admin=True,
    )
    hackathon_id = create_draft(client, token)

    first_response = client.patch(
        f"/api/v1/hackathons/{hackathon_id}",
        json={
            "event_start": "2026-11-20T10:00:00Z",
            "event_end": "2026-11-25T10:00:00Z",
        },
        headers=auth_headers(token),
    )
    assert first_response.status_code == 200, first_response.text

    response = client.patch(
        f"/api/v1/hackathons/{hackathon_id}",
        json={"event_end": "2026-11-15T10:00:00Z"},
        headers=auth_headers(token),
    )

    assert response.status_code == 422
    assert "Event end cannot be before event start." in response.text
