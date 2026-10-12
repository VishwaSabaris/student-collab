from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.core.config import JWT_SECRET
from app.core.dependencies import get_current_user
from app.core.security import create_access_token
from app.models.user import User


class FakeDB:
    def __init__(self, user=None):
        self.user = user

    def get(self, model, user_id):
        if self.user and self.user.id == user_id:
            return self.user
        return None


def make_user(is_active=True):
    user = User(
        email="student@example.com",
        password_hash="test-hash",
        is_active=is_active,
    )
    user.id = uuid4()
    return user


def make_credentials(token):
    return HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token,
    )


def test_valid_token_returns_active_user():
    user = make_user()
    token = create_access_token(str(user.id), JWT_SECRET)

    result = get_current_user(make_credentials(token), FakeDB(user))

    assert result.id == user.id


def test_invalid_token_is_rejected():
    user = make_user()

    try:
        get_current_user(make_credentials("invalid.token.value"), FakeDB(user))
    except HTTPException as exc:
        assert exc.status_code == 401
    else:
        raise AssertionError("Invalid token should be rejected")


def test_expired_token_is_rejected():
    user = make_user()
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": str(user.id),
            "iat": now - timedelta(minutes=10),
            "exp": now - timedelta(minutes=5),
        },
        JWT_SECRET,
        algorithm="HS256",
    )

    try:
        get_current_user(make_credentials(token), FakeDB(user))
    except HTTPException as exc:
        assert exc.status_code == 401
    else:
        raise AssertionError("Expired token should be rejected")


def test_inactive_user_is_rejected():
    user = make_user(is_active=False)
    token = create_access_token(str(user.id), JWT_SECRET)

    try:
        get_current_user(make_credentials(token), FakeDB(user))
    except HTTPException as exc:
        assert exc.status_code == 401
    else:
        raise AssertionError("Inactive user should be rejected")


def test_deleted_user_is_rejected():
    user = make_user()
    token = create_access_token(str(user.id), JWT_SECRET)

    try:
        get_current_user(make_credentials(token), FakeDB())
    except HTTPException as exc:
        assert exc.status_code == 401
    else:
        raise AssertionError("Missing user should be rejected")
