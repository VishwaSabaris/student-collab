from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import JWT_SECRET
from app.core.dependencies import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.hackathon import Hackathon
from app.models.learning_interest import LearningInterest
from app.models.student_profile import StudentProfile
from app.models.student_project import StudentProject
from app.models.student_skill import StudentSkill
from app.models.user import User


def make_client(session) -> TestClient:
    def override_db():
        yield session

    app.dependency_overrides[get_db] = override_db
    return TestClient(app)


def test_user_and_profile_persistence_and_cascade(pg_session):
    user = User(
        email=f"persist-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
        is_active=True,
        is_admin=False,
    )
    pg_session.add(user)
    pg_session.flush()

    profile = StudentProfile(
        user_id=user.id,
        full_name="Ada Lovelace",
        college="Analytical Engine Institute",
        department="Computer Science",
        year_of_study=3,
        bio="First programmer",
    )
    pg_session.add(profile)
    pg_session.flush()

    fetched_profile = pg_session.get(StudentProfile, user.id)
    assert fetched_profile is not None
    assert fetched_profile.full_name == "Ada Lovelace"

    pg_session.delete(user)
    pg_session.flush()
    assert pg_session.get(StudentProfile, user.id) is None


def test_duplicate_user_email_rejected(pg_session):
    email = f"dup-{uuid4()}@example.com"
    pg_session.add(User(email=email, password_hash=hash_password("StrongPass123!")))
    pg_session.flush()

    pg_session.add(User(email=email, password_hash=hash_password("StrongPass123!")))
    with pytest.raises(IntegrityError):
        pg_session.flush()
    pg_session.rollback()


def test_foreign_key_constraint_rejects_orphan_profile(pg_session):
    orphan = StudentProfile(
        user_id=uuid4(),
        full_name="Orphan Student",
    )
    pg_session.add(orphan)
    with pytest.raises(IntegrityError):
        pg_session.flush()
    pg_session.rollback()


def test_skill_persistence_constraints_and_case_insensitive_duplicate(pg_session):
    user = User(
        email=f"skills-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
    )
    pg_session.add(user)
    pg_session.flush()

    pg_session.add(
        StudentSkill(
            user_id=user.id,
            name="Python",
            category="technical",
            proficiency="advanced",
        )
    )
    pg_session.flush()

    # Duplicate case-insensitive skill name for same user should fail
    pg_session.add(
        StudentSkill(
            user_id=user.id,
            name="python",
            category="technical",
            proficiency="beginner",
        )
    )
    with pytest.raises(IntegrityError):
        pg_session.flush()
    pg_session.rollback()

    # Invalid category should fail CHECK constraint
    user2 = User(
        email=f"skills2-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
    )
    pg_session.add(user2)
    pg_session.flush()
    pg_session.add(
        StudentSkill(
            user_id=user2.id,
            name="FastAPI",
            category="invalid_category",
            proficiency="advanced",
        )
    )
    with pytest.raises(IntegrityError):
        pg_session.flush()
    pg_session.rollback()


def test_learning_interest_persistence_and_duplicate_prevention(pg_session):
    user = User(
        email=f"interest-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
    )
    pg_session.add(user)
    pg_session.flush()

    pg_session.add(
        LearningInterest(
            user_id=user.id,
            topic="Distributed Systems",
            status="learning",
        )
    )
    pg_session.flush()

    pg_session.add(
        LearningInterest(
            user_id=user.id,
            topic="distributed systems",
            status="interested",
        )
    )
    with pytest.raises(IntegrityError):
        pg_session.flush()
    pg_session.rollback()


def test_project_persistence_and_fk_constraint(pg_session):
    user = User(
        email=f"project-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
    )
    pg_session.add(user)
    pg_session.flush()

    project = StudentProject(
        user_id=user.id,
        title="HackMate",
        description="Team collaboration platform",
        technologies="FastAPI, React, PostgreSQL",
        github_url="https://github.com/example/hackmate",
    )
    pg_session.add(project)
    pg_session.flush()

    fetched = pg_session.get(StudentProject, project.id)
    assert fetched is not None
    assert fetched.title == "HackMate"

    orphan = StudentProject(
        user_id=uuid4(),
        title="Orphan",
        description="Should fail",
        technologies="None",
    )
    pg_session.add(orphan)
    with pytest.raises(IntegrityError):
        pg_session.flush()
    pg_session.rollback()


def test_hackathon_persistence_and_duplicate_prevention(pg_session):
    url = f"https://devpost.com/hackathons/{uuid4()}"
    h1 = Hackathon(
        title="AI Hack 2026",
        platform="devpost",
        source_url=url,
        application_url=url,
        mode="online",
        status="published",
        registration_deadline=datetime.now(UTC) + timedelta(days=10),
    )
    pg_session.add(h1)
    pg_session.flush()

    h2 = Hackathon(
        title="AI Hack Duplicate",
        platform="devpost",
        source_url=url,
        application_url=url,
        mode="online",
        status="draft",
    )
    pg_session.add(h2)
    with pytest.raises(IntegrityError):
        pg_session.flush()
    pg_session.rollback()


def test_transaction_rollback_isolation_step_one(pg_session):
    email = "isolation-check@example.com"
    pg_session.add(User(email=email, password_hash=hash_password("StrongPass123!")))
    pg_session.flush()
    assert pg_session.scalar(select(User).where(User.email == email)) is not None


def test_transaction_rollback_isolation_step_two(pg_session):
    # Must NOT see data from previous test because each test rolls back
    assert (
        pg_session.scalar(
            select(User).where(User.email == "isolation-check@example.com")
        )
        is None
    )


def test_authorization_database_behavior(pg_session):
    active_user = User(
        email=f"active-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
        is_active=True,
        is_admin=False,
    )
    inactive_user = User(
        email=f"inactive-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
        is_active=False,
        is_admin=False,
    )
    admin_user = User(
        email=f"admin-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
        is_active=True,
        is_admin=True,
    )
    pg_session.add_all([active_user, inactive_user, admin_user])
    pg_session.flush()

    client = make_client(pg_session)
    try:
        inactive_token = create_access_token(str(inactive_user.id), JWT_SECRET)
        res_inactive = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {inactive_token}"},
        )
        assert res_inactive.status_code == 401

        active_token = create_access_token(str(active_user.id), JWT_SECRET)
        res_me = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {active_token}"},
        )
        assert res_me.status_code == 200
        assert res_me.json()["is_admin"] is False

        res_admin_forbidden = client.post(
            "/api/v1/hackathons",
            headers={"Authorization": f"Bearer {active_token}"},
            json={
                "title": "Unauthorized Hack",
                "platform": "manual",
                "application_url": "https://example.com/hack",
                "mode": "online",
            },
        )
        assert res_admin_forbidden.status_code == 403

        admin_token = create_access_token(str(admin_user.id), JWT_SECRET)
        res_admin_ok = client.post(
            "/api/v1/hackathons",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "title": "Admin Created Hack",
                "platform": "manual",
                "application_url": "https://example.com/hack",
                "mode": "online",
            },
        )
        assert res_admin_ok.status_code == 201
    finally:
        app.dependency_overrides.clear()
