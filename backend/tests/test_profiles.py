from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.models.student_profile import StudentProfile
from app.routers.profiles import get_db

client = TestClient(app)


class FakeSession:
    def __init__(self, user=None, profile=None):
        self.user = user
        self.profile = profile
        self.added = None
        self.committed = False

    def get(self, model, key):
        if model.__name__ == "User":
            return self.user
        if model.__name__ == "StudentProfile":
            return self.profile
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


def override_db(session):
    def dependency():
        yield session

    app.dependency_overrides[get_db] = dependency


def teardown_function():
    app.dependency_overrides.clear()


def test_create_profile():
    user_id = uuid4()
    session = FakeSession(user=object())
    override_db(session)

    response = client.post(
        "/api/v1/profiles",
        json={
            "user_id": str(user_id),
            "full_name": "Test Student",
            "college": "Test College",
            "year_of_study": 2,
        },
    )

    assert response.status_code == 201
    assert response.json()["user_id"] == str(user_id)
    assert response.json()["full_name"] == "Test Student"
    assert session.committed


def test_create_profile_rejects_missing_user():
    session = FakeSession()
    override_db(session)

    response = client.post(
        "/api/v1/profiles",
        json={
            "user_id": str(uuid4()),
            "full_name": "Test Student",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found."


def test_get_profile():
    user_id = uuid4()
    session = FakeSession(profile=make_profile(user_id))
    override_db(session)

    response = client.get(f"/api/v1/profiles/{user_id}")

    assert response.status_code == 200
    assert response.json()["full_name"] == "Test Student"


def test_get_missing_profile():
    session = FakeSession()
    override_db(session)

    response = client.get(f"/api/v1/profiles/{uuid4()}")

    assert response.status_code == 404


def test_update_profile():
    user_id = uuid4()
    session = FakeSession(profile=make_profile(user_id))
    override_db(session)

    response = client.put(
        f"/api/v1/profiles/{user_id}",
        json={"bio": "Looking for hackathon teammates."},
    )

    assert response.status_code == 200
    assert response.json()["bio"] == "Looking for hackathon teammates."
    assert session.committed


def test_create_profile_rejects_invalid_study_year():
    response = client.post(
        "/api/v1/profiles",
        json={
            "user_id": str(uuid4()),
            "full_name": "Test Student",
            "year_of_study": 99,
        },
    )

    assert response.status_code == 422
