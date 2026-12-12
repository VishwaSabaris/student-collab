from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import JWT_SECRET
from app.core.dependencies import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.models.verification import EmailVerificationToken
from app.routers import verification as ver_router


def _auth_headers(user: User) -> dict[str, str]:
    token = create_access_token(str(user.id), JWT_SECRET)
    return {"Authorization": f"Bearer {token}"}


def test_profile_verification_email_github_and_admin_review(pg_session, monkeypatch):
    ver_router._email_verify_buckets.clear()
    student = User(
        email=f"student-{uuid4()}@mit.edu",
        password_hash=hash_password("StrongPass123!"),
        is_active=True,
    )
    admin = User(
        email=f"admin-{uuid4()}@hackmate.dev",
        password_hash=hash_password("StrongPass123!"),
        is_active=True,
        is_admin=True,
    )
    pg_session.add_all([student, admin])
    pg_session.flush()
    pg_session.add(
        StudentProfile(
            user_id=student.id,
            full_name="Verified Builder",
            linkedin_url="https://linkedin.com/in/builder",
            linkedin_linked=True,
        )
    )
    pg_session.flush()

    def override_db():
        yield pg_session

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    sent: list[tuple[str, str]] = []
    monkeypatch.setattr(ver_router, "is_smtp_configured", lambda: True)
    monkeypatch.setattr(
        ver_router,
        "send_verification_email",
        lambda recipient, tok: sent.append((recipient, tok)),
    )

    try:
        # 1. College email verification
        res_req = client.post(
            "/api/v1/verification/email/request",
            headers=_auth_headers(student),
        )
        assert res_req.status_code == 200
        assert len(sent) == 1
        raw_token = sent[0][1]

        token_row = pg_session.scalar(
            select(EmailVerificationToken).where(
                EmailVerificationToken.user_id == student.id
            )
        )
        assert token_row is not None
        assert token_row.token_hash != raw_token

        res_conf = client.post(
            "/api/v1/verification/email/confirm",
            headers=_auth_headers(student),
            json={"token": raw_token},
        )
        assert res_conf.status_code == 200

        # Token reuse blocked
        res_reuse = client.post(
            "/api/v1/verification/email/confirm",
            headers=_auth_headers(student),
            json={"token": raw_token},
        )
        assert res_reuse.status_code == 400

        # 2. GitHub OAuth start & state validation
        monkeypatch.setenv("GITHUB_CLIENT_ID", "test-client-id")
        monkeypatch.setenv("GITHUB_CLIENT_SECRET", "test-client-secret")
        res_gh_start = client.get(
            "/api/v1/verification/github/start",
            headers=_auth_headers(student),
        )
        assert res_gh_start.status_code == 200
        assert (
            "github.com/login/oauth/authorize"
            in res_gh_start.json()["authorization_url"]
        )

        # Tampered state rejected
        res_bad_state = client.post(
            "/api/v1/verification/github/callback",
            headers=_auth_headers(student),
            json={"code": "abc123", "state": "invalid.state.token"},
        )
        assert res_bad_state.status_code == 400

        # 3. Student requests identity review, non-admin cannot approve, admin approves
        res_id_req = client.post(
            "/api/v1/verification/identity/request",
            headers=_auth_headers(student),
        )
        assert res_id_req.status_code == 200

        assert (
            client.patch(
                f"/api/v1/admin/verifications/{student.id}",
                headers=_auth_headers(student),
                json={"status": "approved"},
            ).status_code
            == 403
        )

        res_approve = client.patch(
            f"/api/v1/admin/verifications/{student.id}",
            headers=_auth_headers(admin),
            json={"status": "approved", "notes": "Student ID verified"},
        )
        assert res_approve.status_code == 200
        assert res_approve.json()["identity_review_status"] == "approved"
    finally:
        ver_router._email_verify_buckets.clear()
        app.dependency_overrides.clear()
