from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.config import JWT_SECRET
from app.core.dependencies import get_current_user
from app.core.security import create_access_token
from app.main import app
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.routers.profiles import get_db


class FakeSession:
    def __init__(self, user=None, profile=None):
        self.user = user
        self.profile = profile
        self.added = None
        self.committed = False

    def get(self, model, key):
        if model.__name__ == "User":
            return self.user if self.user and self.user.id == key else None
        if model.__name__ == "StudentProfile":
            return (
                self.profile if self.profile and self.profile.user_id == key else None
            )
        return None

    def add(self, instance):
        self.added = instance

    def commit(self):
        self.committed = True
        if self.added is not None:
            self.profile = self.added

    def refresh(self, instance):
        now = datetime.now(UTC)
        instance.created_at = now
        instance.updated_at = now

    def rollback(self):
        self.committed = False

    def close(self):
        pass


def make_user(user_id=None):
    user = User(
        email="student@example.com",
        password_hash="test-hash",
        is_active=True,
    )
    user.id = user_id or uuid4()
    user.created_at = datetime.now(UTC)
    user.updated_at = user.created_at
    return user


def make_profile(user_id):
    now = datetime.now(UTC)
    return StudentProfile(
        user_id=user_id,
        full_name="Test Student",
        college="Test College",
        department="CSE",
        year_of_study=2,
        bio=None,
        github_url=None,
        linkedin_url=None,
        created_at=now,
        updated_at=now,
    )


def override_dependencies(session, user):
    def override_db():
        yield session

    def override_current_user():
        return user

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_current_user


def auth_headers(user):
    token = create_access_token(str(user.id), JWT_SECRET)
    return {"Authorization": f"Bearer {token}"}


client = TestClient(app)


def teardown_function():
    app.dependency_overrides.clear()


def test_create_profile():
    user = make_user()
    session = FakeSession(user=user)
    override_dependencies(session, user)

    response = client.post(
        "/api/v1/profiles",
        headers=auth_headers(user),
        json={
            "full_name": "Test Student",
            "college": "Test College",
            "year_of_study": 2,
        },
    )

    assert response.status_code == 201
    assert response.json()["user_id"] == str(user.id)
    assert response.json()["full_name"] == "Test Student"
    assert session.committed


def test_create_profile_rejects_missing_user():
    user = make_user()
    session = FakeSession()
    override_dependencies(session, user)

    response = client.post(
        "/api/v1/profiles",
        headers=auth_headers(user),
        json={"full_name": "Test Student"},
    )

    assert response.status_code == 201
    assert response.json()["user_id"] == str(user.id)


def test_create_profile_rejects_existing_profile():
    user = make_user()
    session = FakeSession(user=user, profile=make_profile(user.id))
    override_dependencies(session, user)

    response = client.post(
        "/api/v1/profiles",
        headers=auth_headers(user),
        json={"full_name": "Another Profile"},
    )

    assert response.status_code == 409


def test_get_profile():
    user = make_user()
    session = FakeSession(user=user, profile=make_profile(user.id))
    override_dependencies(session, user)

    response = client.get(
        f"/api/v1/profiles/{user.id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "Test Student"


def test_get_missing_profile():
    user = make_user()
    session = FakeSession(user=user)
    override_dependencies(session, user)

    response = client.get(
        f"/api/v1/profiles/{user.id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 404


def test_update_profile():
    user = make_user()
    session = FakeSession(user=user, profile=make_profile(user.id))
    override_dependencies(session, user)

    response = client.put(
        f"/api/v1/profiles/{user.id}",
        headers=auth_headers(user),
        json={"bio": "Looking for hackathon teammates."},
    )

    assert response.status_code == 200
    assert response.json()["bio"] == "Looking for hackathon teammates."
    assert session.committed


def test_create_profile_rejects_invalid_study_year():
    user = make_user()
    session = FakeSession(user=user)
    override_dependencies(session, user)

    response = client.post(
        "/api/v1/profiles",
        headers=auth_headers(user),
        json={
            "full_name": "Test Student",
            "year_of_study": 99,
        },
    )

    assert response.status_code == 422


def test_profile_endpoints_reject_unauthenticated_requests():
    app.dependency_overrides.clear()

    response = client.post(
        "/api/v1/profiles",
        json={"full_name": "Test Student"},
    )

    assert response.status_code == 401


def test_user_cannot_read_another_users_profile():
    user = make_user()
    other_user = make_user()
    session = FakeSession(user=user, profile=make_profile(other_user.id))
    override_dependencies(session, user)

    response = client.get(
        f"/api/v1/profiles/{other_user.id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 403


def test_user_cannot_update_another_users_profile():
    user = make_user()
    other_user = make_user()
    session = FakeSession(user=user, profile=make_profile(other_user.id))
    override_dependencies(session, user)

    response = client.put(
        f"/api/v1/profiles/{other_user.id}",
        headers=auth_headers(user),
        json={"bio": "Unauthorized change"},
    )

    assert response.status_code == 403
    assert not session.committed
