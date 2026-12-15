import hashlib
import os
import secrets
import smtplib
import time
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import httpx
import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import JWT_SECRET
from app.core.dependencies import get_current_user, get_db
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.models.verification import EmailVerificationToken
from app.services.email_service import (
    EmailConfigurationError,
    is_smtp_configured,
    send_verification_email,
)

router = APIRouter(prefix="/api/v1/verification", tags=["Profile Verification"])

_email_verify_buckets: dict[str, list[float]] = defaultdict(list)


def _check_rate_limit(key: str, limit: int = 5, window: int = 900) -> None:
    now = time.monotonic()
    recent = [ts for ts in _email_verify_buckets[key] if ts > now - window]
    if len(recent) >= limit:
        _email_verify_buckets[key] = recent
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many verification requests. Please try again later.",
        )
    recent.append(now)
    _email_verify_buckets[key] = recent


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class EmailVerifyConfirmRequest(BaseModel):
    token: str = Field(min_length=16, max_length=256)


class GitHubCallbackRequest(BaseModel):
    code: str = Field(min_length=4, max_length=256)
    state: str = Field(min_length=16, max_length=1024)


@router.get("/status")
def get_verification_capabilities() -> dict[str, bool]:
    """Report which external verification providers are configured."""
    gh_id = os.getenv("GITHUB_CLIENT_ID", "").strip()
    gh_secret = os.getenv("GITHUB_CLIENT_SECRET", "").strip()
    return {
        "email_verification_enabled": is_smtp_configured(),
        "github_oauth_enabled": bool(gh_id and gh_secret),
    }


@router.post("/email/request")
def request_college_email_verification(
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> dict[str, str]:
    _check_rate_limit(f"user:{current_user.id}")

    profile = db.get(StudentProfile, current_user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Create your student profile before requesting verification.",
        )
    if profile.college_email_verified:
        return {"detail": "College email is already verified."}

    if not is_smtp_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SMTP is not configured on the server.",
        )

    now = datetime.now(UTC)
    open_tokens = db.scalars(
        select(EmailVerificationToken).where(
            EmailVerificationToken.user_id == current_user.id,
            EmailVerificationToken.used_at.is_(None),
        )
    ).all()
    for tok in open_tokens:
        tok.used_at = now

    raw_token = secrets.token_urlsafe(32)
    db.add(
        EmailVerificationToken(
            user_id=current_user.id,
            token_hash=_hash_token(raw_token),
            expires_at=now + timedelta(hours=24),
        )
    )
    db.commit()

    try:
        send_verification_email(current_user.email, raw_token)
    except EmailConfigurationError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SMTP is not configured.",
        ) from None
    except (smtplib.SMTPException, OSError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to deliver verification email.",
        ) from None

    return {"detail": "Verification email sent to your registered email address."}


@router.post("/email/confirm")
def confirm_college_email_verification(
    payload: EmailVerifyConfirmRequest,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> dict[str, str]:
    token_hash = _hash_token(payload.token.strip())
    record = db.scalar(
        select(EmailVerificationToken).where(
            EmailVerificationToken.token_hash == token_hash,
            EmailVerificationToken.user_id == current_user.id,
        )
    )
    if record is None or record.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used verification token.",
        )

    now = datetime.now(UTC)
    exp = (
        record.expires_at.replace(tzinfo=UTC)
        if record.expires_at.tzinfo is None
        else record.expires_at
    )
    if exp < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification token has expired.",
        )

    profile = db.get(StudentProfile, current_user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found.",
        )

    record.used_at = now
    profile.college_email_verified = True
    profile.college_email_verified_at = now
    db.commit()
    return {"detail": "College email verified successfully."}


@router.get("/github/start")
def start_github_verification(
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> dict[str, str]:
    client_id = os.getenv("GITHUB_CLIENT_ID", "").strip()
    client_secret = os.getenv("GITHUB_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GitHub OAuth is not configured on the server.",
        )

    now = datetime.now(UTC)
    state = jwt.encode(
        {
            "sub": str(current_user.id),
            "purpose": "github_verify",
            "nonce": secrets.token_hex(12),
            "exp": now + timedelta(minutes=15),
        },
        JWT_SECRET,
        algorithm="HS256",
    )
    redirect_uri = os.getenv(
        "GITHUB_REDIRECT_URI",
        f"{os.getenv('FRONTEND_URL', 'http://localhost:5173').rstrip('/')}/",
    )
    params = urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "scope": "read:user",
            "state": state,
        }
    )
    return {
        "authorization_url": f"https://github.com/login/oauth/authorize?{params}",
        "state": state,
    }


@router.post("/github/callback")
def complete_github_verification(
    payload: GitHubCallbackRequest,
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> dict[str, str]:
    client_id = os.getenv("GITHUB_CLIENT_ID", "").strip()
    client_secret = os.getenv("GITHUB_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GitHub OAuth is not configured on the server.",
        )

    try:
        decoded = jwt.decode(payload.state, JWT_SECRET, algorithms=["HS256"])
        if decoded.get("purpose") != "github_verify" or decoded.get("sub") != str(
            current_user.id
        ):
            raise ValueError("Invalid state subject or purpose.")
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired GitHub OAuth state.",
        ) from None

    with httpx.Client(timeout=15) as client:
        token_res = client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "code": payload.code,
            },
        )
        token_data = token_res.json() if token_res.status_code == 200 else {}
        gh_access_token = token_data.get("access_token")
        if not gh_access_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to exchange GitHub authorization code.",
            )

        user_res = client.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {gh_access_token}",
                "Accept": "application/vnd.github+json",
            },
        )
        if user_res.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to fetch GitHub profile.",
            )
        gh_login = user_res.json().get("login")
        if not gh_login:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="GitHub account did not return a username.",
            )

    profile = db.get(StudentProfile, current_user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found.",
        )

    profile.github_verified = True
    profile.github_username = str(gh_login)
    profile.github_verified_at = datetime.now(UTC)
    profile.github_url = f"https://github.com/{gh_login}"
    db.commit()
    return {
        "detail": "GitHub ownership verified.",
        "github_username": str(gh_login),
    }


@router.delete("/github")
def disconnect_github_verification(
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> dict[str, str]:
    profile = db.get(StudentProfile, current_user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found.",
        )
    profile.github_verified = False
    profile.github_username = None
    profile.github_verified_at = None
    db.commit()
    return {"detail": "GitHub verification disconnected."}


@router.post("/identity/request")
def request_identity_review(
    db: Session = Depends(get_db),  # noqa: B008
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> dict[str, str]:
    profile = db.get(StudentProfile, current_user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Create your profile before requesting identity review.",
        )
    if profile.identity_review_status == "approved":
        return {"detail": "Identity is already approved."}

    profile.identity_review_status = "pending"
    db.commit()
    return {"detail": "Identity review submitted to administrators."}
