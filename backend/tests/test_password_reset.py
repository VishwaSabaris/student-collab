from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.dependencies import get_db
from app.core.security import hash_password, verify_password
from app.main import app
from app.models.password_reset import PasswordResetToken
from app.models.user import User
from app.routers import auth as auth_router


def test_forgot_password_workflow_security_and_rate_limit(pg_session, monkeypatch):
    auth_router._reset_rate_buckets.clear()
    email = f"reset-{uuid4()}@example.com"
    user = User(
        email=email,
        password_hash=hash_password("OldPassword123!"),
        is_active=True,
    )
    pg_session.add(user)
    pg_session.flush()

    def override_db():
        yield pg_session

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)

    sent_emails: list[tuple[str, str]] = []
    monkeypatch.setattr(auth_router, "is_smtp_configured", lambda: True)
    monkeypatch.setattr(
        auth_router,
        "send_password_reset_email",
        lambda recipient, token: sent_emails.append((recipient, token)),
    )

    try:
        # Unknown email returns identical generic 200 without sending email
        res_unknown = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": f"nobody-{uuid4()}@example.com"},
        )
        assert res_unknown.status_code == 200
        assert sent_emails == []

        # Known email sends token and stores ONLY token_hash
        res_known = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": email},
        )
        assert res_known.status_code == 200
        assert res_known.json()["detail"] == res_unknown.json()["detail"]
        assert len(sent_emails) == 1
        raw_token = sent_emails[0][1]

        token_row = pg_session.scalar(
            select(PasswordResetToken).where(PasswordResetToken.user_id == user.id)
        )
        assert token_row is not None
        assert token_row.token_hash != raw_token
        assert len(token_row.token_hash) == 64

        # Verify token endpoint
        res_verify = client.post(
            "/api/v1/auth/reset-password/verify",
            json={"token": raw_token},
        )
        assert res_verify.status_code == 200
        assert res_verify.json() == {"valid": True}

        # Reset password
        res_confirm = client.post(
            "/api/v1/auth/reset-password",
            json={"token": raw_token, "new_password": "NewStrongPassword123!"},
        )
        assert res_confirm.status_code == 200

        pg_session.refresh(user)
        assert verify_password("NewStrongPassword123!", user.password_hash)

        # Token reuse prevented
        res_reuse = client.post(
            "/api/v1/auth/reset-password",
            json={"token": raw_token, "new_password": "AnotherPassword123!"},
        )
        assert res_reuse.status_code == 400

        # Expired token rejected
        expired_raw = "expired-token-value-1234567890"
        pg_session.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=auth_router._hash_reset_token(expired_raw),
                expires_at=datetime.now(UTC) - timedelta(minutes=5),
            )
        )
        pg_session.flush()
        res_expired = client.post(
            "/api/v1/auth/reset-password/verify",
            json={"token": expired_raw},
        )
        assert res_expired.status_code == 400

        # Rate limiting (after 5 requests from same IP)
        for _ in range(3):
            client.post("/api/v1/auth/forgot-password", json={"email": email})
        res_limited = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": email},
        )
        assert res_limited.status_code == 429
    finally:
        auth_router._reset_rate_buckets.clear()
        app.dependency_overrides.clear()
