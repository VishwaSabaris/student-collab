from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.security import verify_password
from app.main import app
from app.routers.auth import get_db


class FakeQuery:
    def __init__(self, session):
        self.session = session
        self.email = None

    def filter(self, condition):
        self.email = condition.right.value
        return self

    def first(self):
        return self.session.users.get(self.email)


class FakeSession:
    def __init__(self):
        self.users = {}
        self.pending_user = None

    def query(self, model):
        return FakeQuery(self)

    def add(self, user):
        self.pending_user = user

    def commit(self):
        user = self.pending_user
        user.id = user.id or uuid4()
        user.is_active = True
        user.created_at = datetime.now(UTC)
        user.updated_at = user.created_at
        self.users[user.email] = user

    def refresh(self, user):
        pass

    def rollback(self):
        self.pending_user = None


def setup_client(session):
    def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def teardown_function():
    app.dependency_overrides.clear()


def test_register_user_successfully():
    session = FakeSession()
    client = setup_client(session)

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "student@example.com",
            "password": "SecurePassword123",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "student@example.com"
    assert data["is_active"] is True
    assert "id" in data
    assert "password_hash" not in data
    assert "password" not in data

    stored_user = session.users["student@example.com"]
    assert stored_user.password_hash != "SecurePassword123"
    assert verify_password(
        "SecurePassword123", stored_user.password_hash
    )


def test_register_duplicate_email_returns_conflict():
    session = FakeSession()
    client = setup_client(session)
    payload = {
        "email": "student@example.com",
        "password": "SecurePassword123",
    }

    first_response = client.post("/api/v1/auth/register", json=payload)
    second_response = client.post("/api/v1/auth/register", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_register_rejects_short_password():
    client = setup_client(FakeSession())

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "student@example.com",
            "password": "short",
        },
    )

    assert response.status_code == 422


def test_register_rejects_invalid_email():
    client = setup_client(FakeSession())

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "not-an-email",
            "password": "SecurePassword123",
        },
    )

    assert response.status_code == 422
