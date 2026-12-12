from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.config import JWT_SECRET
from app.core.dependencies import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.learning_interest import LearningInterest
from app.models.student_profile import StudentProfile
from app.models.student_project import StudentProject
from app.models.student_skill import StudentSkill
from app.models.user import User


def test_discover_students_filters_and_exclusions(pg_session):
    me = User(
        email=f"me-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
        is_active=True,
    )
    alice = User(
        email=f"alice-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
        is_active=True,
    )
    bob = User(
        email=f"bob-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
        is_active=True,
    )
    inactive = User(
        email=f"inactive-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
        is_active=False,
    )
    pg_session.add_all([me, alice, bob, inactive])
    pg_session.flush()

    pg_session.add_all(
        [
            StudentProfile(user_id=me.id, full_name="Current User", college="MIT"),
            StudentProfile(
                user_id=alice.id,
                full_name="Alice Builder",
                college="Stanford",
                department="CS",
            ),
            StudentProfile(
                user_id=bob.id,
                full_name="Bob Designer",
                college="Berkeley",
                department="Design",
            ),
            StudentProfile(
                user_id=inactive.id,
                full_name="Inactive User",
                college="Hidden",
            ),
        ]
    )
    pg_session.add(
        StudentSkill(
            user_id=alice.id,
            name="PyTorch",
            category="technical",
            proficiency="advanced",
        )
    )
    pg_session.add(
        LearningInterest(
            user_id=alice.id,
            topic="Generative AI",
            status="learning",
        )
    )
    pg_session.add(
        StudentProject(
            user_id=alice.id,
            title="Vision Bot",
            description="CV project",
            technologies="PyTorch, FastAPI",
        )
    )
    pg_session.flush()

    def override_db():
        yield pg_session

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)
    token = create_access_token(str(me.id), JWT_SECRET)
    headers = {"Authorization": f"Bearer {token}"}

    try:
        res_all = client.get("/api/v1/students", headers=headers)
        assert res_all.status_code == 200
        names = [item["full_name"] for item in res_all.json()["items"]]
        assert "Alice Builder" in names
        assert "Bob Designer" in names
        assert "Current User" not in names
        assert "Inactive User" not in names

        res_skill = client.get("/api/v1/students?skill=pytorch", headers=headers)
        assert res_skill.status_code == 200
        assert [item["full_name"] for item in res_skill.json()["items"]] == [
            "Alice Builder"
        ]
        assert res_skill.json()["items"][0]["skills"][0]["name"] == "PyTorch"
        assert res_skill.json()["items"][0]["projects"][0]["title"] == "Vision Bot"

        res_topic = client.get("/api/v1/students?topic=generative", headers=headers)
        assert res_topic.status_code == 200
        assert [item["full_name"] for item in res_topic.json()["items"]] == [
            "Alice Builder"
        ]
    finally:
        app.dependency_overrides.clear()
