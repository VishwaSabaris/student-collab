from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.core.dependencies import get_current_user, get_db
from app.main import app
from app.models.learning_interest import LearningInterest
from app.models.user import User

NOW = datetime.now(UTC)


class FakeResult:
    def __init__(self, items):
        self.items = items

    def all(self):
        return self.items


class FakeSession:
    def __init__(self):
        self.interests = []
        self.added = None
        self.deleted = None
        self.committed = False
        self.rolled_back = False

    def add(self, instance):
        self.added = instance

    def commit(self):
        if isinstance(self.added, LearningInterest):
            duplicate = any(
                item.user_id == self.added.user_id
                and item.topic.casefold() == self.added.topic.casefold()
                and item.id != self.added.id
                for item in self.interests
            )
            if duplicate:
                raise IntegrityError("duplicate topic", {}, Exception())

            if self.added not in self.interests:
                self.interests.append(self.added)

        for index, first in enumerate(self.interests):
            for second in self.interests[index + 1 :]:
                if (
                    first.user_id == second.user_id
                    and first.topic.casefold() == second.topic.casefold()
                ):
                    raise IntegrityError("duplicate topic", {}, Exception())

        if self.deleted in self.interests:
            self.interests.remove(self.deleted)

        self.committed = True

    def refresh(self, instance):
        if isinstance(instance, LearningInterest):
            if instance.id is None:
                instance.id = uuid4()
            instance.created_at = NOW
            instance.updated_at = NOW

    def rollback(self):
        self.rolled_back = True
        self.added = None

    def delete(self, instance):
        self.deleted = instance

    def scalar(self, statement):
        params = statement.compile().params
        interest_id = next(
            value for key, value in params.items() if key.startswith("id_")
        )
        user_id = next(
            value for key, value in params.items() if key.startswith("user_id_")
        )

        for interest in self.interests:
            if interest.id == interest_id and interest.user_id == user_id:
                return interest
        return None

    def scalars(self, statement):
        params = statement.compile().params
        user_id = next(
            value for key, value in params.items() if key.startswith("user_id_")
        )
        items = sorted(
            [interest for interest in self.interests if interest.user_id == user_id],
            key=lambda interest: interest.topic,
        )
        return FakeResult(items)


def make_user():
    user = User(
        email=f"{uuid4()}@example.com",
        password_hash="test-hash",
        is_active=True,
    )
    user.id = uuid4()
    user.created_at = NOW
    user.updated_at = NOW
    return user


def make_interest(user_id, topic="Python", status="interested"):
    return LearningInterest(
        id=uuid4(),
        user_id=user_id,
        topic=topic,
        status=status,
        created_at=NOW,
        updated_at=NOW,
    )


def setup_client(user=None, session=None):
    user = user or make_user()
    session = session or FakeSession()

    def override_current_user():
        return user

    def override_db():
        yield session

    app.dependency_overrides[get_current_user] = override_current_user
    app.dependency_overrides[get_db] = override_db

    return TestClient(app), user, session


def teardown_function():
    app.dependency_overrides.clear()


def test_create_learning_interest():
    client, user, session = setup_client()

    response = client.post(
        "/api/v1/learning-interests",
        json={"topic": "  Python  ", "status": "learning"},
    )

    assert response.status_code == 201
    assert response.json()["topic"] == "Python"
    assert response.json()["status"] == "learning"
    assert response.json()["user_id"] == str(user.id)
    assert session.committed


def test_create_learning_interest_uses_default_status():
    client, _, _ = setup_client()

    response = client.post(
        "/api/v1/learning-interests",
        json={"topic": "FastAPI"},
    )

    assert response.status_code == 201
    assert response.json()["status"] == "interested"


def test_list_interests_only_returns_current_users_interests():
    client, user, session = setup_client()
    session.interests.extend(
        [
            make_interest(user.id, "Python"),
            make_interest(uuid4(), "Private topic"),
            make_interest(user.id, "AWS"),
        ]
    )

    response = client.get("/api/v1/learning-interests")

    assert response.status_code == 200
    assert [item["topic"] for item in response.json()] == ["AWS", "Python"]


def test_update_learning_interest():
    client, user, session = setup_client()
    interest = make_interest(user.id)
    session.interests.append(interest)

    response = client.patch(
        f"/api/v1/learning-interests/{interest.id}",
        json={"topic": "FastAPI", "status": "comfortable"},
    )

    assert response.status_code == 200
    assert response.json()["topic"] == "FastAPI"
    assert response.json()["status"] == "comfortable"
    assert session.committed


def test_delete_learning_interest():
    client, user, session = setup_client()
    interest = make_interest(user.id)
    session.interests.append(interest)

    response = client.delete(f"/api/v1/learning-interests/{interest.id}")

    assert response.status_code == 204
    assert session.deleted is interest
    assert interest not in session.interests
    assert session.committed


def test_user_cannot_read_another_users_interest():
    client, _, session = setup_client()
    interest = make_interest(uuid4())
    session.interests.append(interest)

    response = client.patch(
        f"/api/v1/learning-interests/{interest.id}",
        json={"status": "learning"},
    )

    assert response.status_code == 404
    assert not session.committed


def test_user_cannot_delete_another_users_interest():
    client, _, session = setup_client()
    interest = make_interest(uuid4())
    session.interests.append(interest)

    response = client.delete(f"/api/v1/learning-interests/{interest.id}")

    assert response.status_code == 404
    assert session.deleted is None


def test_create_interest_rejects_blank_topic():
    client, _, _ = setup_client()

    response = client.post(
        "/api/v1/learning-interests",
        json={"topic": "   "},
    )

    assert response.status_code == 422


def test_create_interest_rejects_invalid_status():
    client, _, _ = setup_client()

    response = client.post(
        "/api/v1/learning-interests",
        json={"topic": "Python", "status": "expert"},
    )

    assert response.status_code == 422


def test_update_interest_rejects_empty_payload():
    client, user, session = setup_client()
    interest = make_interest(user.id)
    session.interests.append(interest)

    response = client.patch(
        f"/api/v1/learning-interests/{interest.id}",
        json={},
    )

    assert response.status_code == 422
    assert not session.committed


def test_update_interest_rejects_null_fields():
    client, user, session = setup_client()
    interest = make_interest(user.id)
    session.interests.append(interest)

    response = client.patch(
        f"/api/v1/learning-interests/{interest.id}",
        json={"topic": None},
    )

    assert response.status_code == 422
    assert not session.committed


def test_create_duplicate_topic_returns_conflict():
    client, user, session = setup_client()
    session.interests.append(make_interest(user.id, "Python"))

    response = client.post(
        "/api/v1/learning-interests",
        json={"topic": "python"},
    )

    assert response.status_code == 409
    assert session.rolled_back


def test_update_to_duplicate_topic_returns_conflict():
    client, user, session = setup_client()
    first = make_interest(user.id, "Python")
    second = make_interest(user.id, "FastAPI")
    session.interests.extend([first, second])

    response = client.patch(
        f"/api/v1/learning-interests/{second.id}",
        json={"topic": "python"},
    )

    assert response.status_code == 409
    assert session.rolled_back
