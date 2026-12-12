from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.config import JWT_SECRET
from app.core.dependencies import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.hackathon import Hackathon
from app.models.student_skill import StudentSkill
from app.models.user import User


def _auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(str(user.id), JWT_SECRET)
    return {"Authorization": f"Bearer {token}"}


def test_saved_hackathons_filters_and_recommendations(pg_session):
    student = User(
        email=f"saved-{uuid4()}@example.com",
        password_hash=hash_password("StrongPass123!"),
        is_active=True,
    )
    pg_session.add(student)
    pg_session.flush()
    pg_session.add(
        StudentSkill(
            user_id=student.id,
            name="PyTorch",
            category="technical",
            proficiency="advanced",
        )
    )

    h1 = Hackathon(
        title="PyTorch AI Summit",
        description="Build with PyTorch",
        platform="manual",
        application_url=f"https://example.com/h1/{uuid4()}",
        mode="online",
        domain="AI/ML",
        category="Students",
        eligibility="Undergraduate",
        is_free=True,
        status="published",
        registration_deadline=datetime.now(UTC) + timedelta(days=5),
    )
    h2 = Hackathon(
        title="FinTech In-Person",
        description="Payments challenge",
        platform="manual",
        application_url=f"https://example.com/h2/{uuid4()}",
        mode="offline",
        domain="FinTech",
        category="Open",
        eligibility="All",
        is_free=False,
        status="published",
        registration_deadline=datetime.now(UTC) + timedelta(days=10),
    )
    pg_session.add_all([h1, h2])
    pg_session.flush()

    def override_db():
        yield pg_session

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    try:
        # Filter by domain & is_free
        res_filt = client.get("/api/v1/hackathons?domain=AI&is_free=true")
        assert res_filt.status_code == 200
        assert [i["title"] for i in res_filt.json()["items"]] == ["PyTorch AI Summit"]

        # Personalized recommendations rank PyTorch AI Summit first
        res_rec = client.get(
            "/api/v1/hackathons/recommended",
            headers=_auth_headers(student),
        )
        assert res_rec.status_code == 200
        assert res_rec.json()[0]["title"] == "PyTorch AI Summit"
        assert "pytorch" in res_rec.json()[0]["recommendation_reason"].lower()

        # Save hackathon & duplicate prevention
        res_save = client.post(
            f"/api/v1/hackathons/{h1.id}/save",
            headers=_auth_headers(student),
        )
        assert res_save.status_code == 201
        assert (
            client.post(
                f"/api/v1/hackathons/{h1.id}/save",
                headers=_auth_headers(student),
            ).status_code
            == 409
        )

        # List saved
        res_saved = client.get(
            "/api/v1/hackathons/saved",
            headers=_auth_headers(student),
        )
        assert res_saved.status_code == 200
        assert [i["id"] for i in res_saved.json()] == [str(h1.id)]

        # Unsave
        res_unsave = client.delete(
            f"/api/v1/hackathons/{h1.id}/save",
            headers=_auth_headers(student),
        )
        assert res_unsave.status_code == 204
    finally:
        app.dependency_overrides.clear()
