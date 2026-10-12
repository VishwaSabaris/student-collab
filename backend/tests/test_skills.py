from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.dependencies import get_current_user, get_db
from app.main import app
from app.models.student_skill import StudentSkill
from app.models.user import User

NOW = datetime.now(UTC)


class FakeResult:
    def __init__(self, items):
        self.items = items

    def all(self):
        return self.items


class FakeSession:
    def __init__(self):
        self.skills = []
        self.added = None
        self.deleted = None
        self.committed = False
        self.rolled_back = False

    def add(self, instance):
        self.added = instance

    def commit(self):
        if self.added is not None and isinstance(self.added, StudentSkill):
            duplicate = any(
                item.user_id == self.added.user_id
                and item.name.casefold() == self.added.name.casefold()
                and item.id != self.added.id
                for item in self.skills
            )
            if duplicate:
                from sqlalchemy.exc import IntegrityError

                raise IntegrityError("duplicate skill", {}, Exception())

            if self.added not in self.skills:
                self.skills.append(self.added)

        self.committed = True

    def refresh(self, instance):
        if isinstance(instance, StudentSkill):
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
        skill_id = next(
            value for key, value in params.items()
            if key.startswith("id_")
        )
        user_id = next(
            value for key, value in params.items()
            if key.startswith("user_id_")
        )

        for skill in self.skills:
            if skill.id == skill_id and skill.user_id == user_id:
                return skill
        return None

    def scalars(self, statement):
        params = statement.compile().params
        user_id = next(
            value for key, value in params.items()
            if key.startswith("user_id_")
        )

        items = sorted(
            [skill for skill in self.skills if skill.user_id == user_id],
            key=lambda skill: skill.name,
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


def make_skill(user_id, name="Python"):
    return StudentSkill(
        id=uuid4(),
        user_id=user_id,
        name=name,
        category="technical",
        proficiency="intermediate",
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


client = TestClient(app)


def teardown_function():
    app.dependency_overrides.clear()


def test_create_skill():
    client, user, session = setup_client()

    response = client.post(
        "/api/v1/skills",
        json={
            "name": "  Python  ",
            "category": "technical",
            "proficiency": "intermediate",
        },
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Python"
    assert response.json()["user_id"] == str(user.id)
    assert session.committed


def test_list_skills_only_returns_current_users_skills():
    client, user, session = setup_client()
    session.skills.extend(
        [make_skill(user.id, "Python"), make_skill(uuid4(), "Java")]
    )

    response = client.get("/api/v1/skills")

    assert response.status_code == 200
    assert [item["name"] for item in response.json()] == ["Python"]


def test_update_skill():
    client, user, session = setup_client()
    skill = make_skill(user.id)
    session.skills.append(skill)

    response = client.patch(
        f"/api/v1/skills/{skill.id}",
        json={"proficiency": "advanced"},
    )

    assert response.status_code == 200
    assert response.json()["proficiency"] == "advanced"
    assert session.committed


def test_delete_skill():
    client, user, session = setup_client()
    skill = make_skill(user.id)
    session.skills.append(skill)

    response = client.delete(f"/api/v1/skills/{skill.id}")

    assert response.status_code == 204
    assert session.deleted is skill
    assert session.committed


def test_user_cannot_update_another_users_skill():
    client, _user, session = setup_client()
    other_user_skill = make_skill(uuid4())
    session.skills.append(other_user_skill)

    response = client.patch(
        f"/api/v1/skills/{other_user_skill.id}",
        json={"name": "Unauthorized"},
    )

    assert response.status_code == 404
    assert not session.committed


def test_user_cannot_delete_another_users_skill():
    client, _user, session = setup_client()
    other_user_skill = make_skill(uuid4())
    session.skills.append(other_user_skill)

    response = client.delete(f"/api/v1/skills/{other_user_skill.id}")

    assert response.status_code == 404
    assert session.deleted is None


def test_create_skill_rejects_invalid_category():
    client, _, _ = setup_client()

    response = client.post(
        "/api/v1/skills",
        json={
            "name": "Python",
            "category": "invalid",
            "proficiency": "beginner",
        },
    )

    assert response.status_code == 422


def test_create_skill_rejects_invalid_proficiency():
    client, _, _ = setup_client()

    response = client.post(
        "/api/v1/skills",
        json={
            "name": "Python",
            "category": "technical",
            "proficiency": "expert",
        },
    )

    assert response.status_code == 422


def test_create_skill_rejects_blank_name():
    client, _, _ = setup_client()

    response = client.post(
        "/api/v1/skills",
        json={
            "name": "   ",
            "category": "technical",
            "proficiency": "beginner",
        },
    )

    assert response.status_code == 422


def test_update_skill_rejects_empty_payload():
    client, user, session = setup_client()
    skill = make_skill(user.id)
    session.skills.append(skill)

    response = client.patch(f"/api/v1/skills/{skill.id}", json={})

    assert response.status_code == 422


def test_update_missing_skill_returns_404():
    client, _, _ = setup_client()

    response = client.patch(
        f"/api/v1/skills/{uuid4()}",
        json={"proficiency": "advanced"},
    )

    assert response.status_code == 404


def test_skills_endpoint_requires_authentication():
    app.dependency_overrides.clear()

    response = client.get("/api/v1/skills")

    assert response.status_code == 401
