import hashlib
import secrets
import smtplib
import time
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import JWT_SECRET
from app.core.dependencies import get_current_user, get_db
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.password_reset import PasswordResetToken
from app.models.user import User
from app.schemas.auth import (
    ForgotPasswordRequest,
    ResetPasswordConfirmRequest,
    ResetTokenVerifyRequest,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)
from app.services.email_service import (
    EmailConfigurationError,
    is_smtp_configured,
    send_password_reset_email,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

RESET_TOKEN_TTL_MINUTES = 30
RATE_LIMIT_WINDOW_SECONDS = 900
RATE_LIMIT_MAX_ATTEMPTS = 5
_reset_rate_buckets: dict[str, list[float]] = defaultdict(list)


def _check_reset_rate_limit(key: str) -> None:
    now = time.monotonic()
    cutoff = now - RATE_LIMIT_WINDOW_SECONDS
    recent = [ts for ts in _reset_rate_buckets[key] if ts > cutoff]
    if len(recent) >= RATE_LIMIT_MAX_ATTEMPTS:
        _reset_rate_buckets[key] = recent
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many password reset requests. Please try again later.",
        )
    recent.append(now)
    _reset_rate_buckets[key] = recent


def _hash_reset_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    payload: UserRegister,
    db: Session = Depends(get_db),  # noqa: B008
) -> User:
    email = str(payload.email).strip().lower()
    existing_user = db.query(User).filter(User.email == email).first()

    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        is_active=True,
        is_admin=False,
    )
    db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not register the account because of a data conflict.",
        ) from None

    return user


@router.post("/login", response_model=TokenResponse)
def login_user(
    payload: UserLogin,
    db: Session = Depends(get_db),  # noqa: B008
) -> TokenResponse:
    email = str(payload.email).strip().lower()
    user = db.query(User).filter(User.email == email).first()

    if user is None or not verify_password(
        payload.password,
        user.password_hash if user is not None else "",
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is inactive.",
        )

    expires_in = 30 * 60
    token = create_access_token(
        subject=str(user.id),
        secret_key=JWT_SECRET,
        expires_minutes=30,
    )

    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
    )


@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> User:
    return current_user


@router.post("/forgot-password")
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, str]:
    email = str(payload.email).strip().lower()
    client_ip = request.client.host if request.client else "unknown"
    _check_reset_rate_limit(f"ip:{client_ip}")
    _check_reset_rate_limit(f"email:{email}")

    if not is_smtp_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Password reset email service is not configured. "
                "Set SMTP_HOST in the server environment."
            ),
        )

    user = db.scalar(select(User).where(User.email == email))
    if user is not None and user.is_active:
        now = datetime.now(UTC)
        # Invalidate any previously issued unused tokens for this user
        open_tokens = db.scalars(
            select(PasswordResetToken).where(
                PasswordResetToken.user_id == user.id,
                PasswordResetToken.used_at.is_(None),
            )
        ).all()
        for tok in open_tokens:
            tok.used_at = now

        raw_token = secrets.token_urlsafe(32)
        reset_record = PasswordResetToken(
            user_id=user.id,
            token_hash=_hash_reset_token(raw_token),
            expires_at=now + timedelta(minutes=RESET_TOKEN_TTL_MINUTES),
        )
        db.add(reset_record)
        db.commit()

        try:
            send_password_reset_email(user.email, raw_token)
        except EmailConfigurationError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Password reset email service is not configured.",
            ) from None
        except (smtplib.SMTPException, OSError):
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to deliver password reset email.",
            ) from None

    return {
        "detail": (
            "If an account with that email exists, a password reset link has been sent."
        )
    }


def _get_valid_reset_token(db: Session, raw_token: str) -> PasswordResetToken:
    token_hash = _hash_reset_token(raw_token.strip())
    record = db.scalar(
        select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
    )
    if record is None or record.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used password reset token.",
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
            detail="Password reset token has expired.",
        )
    return record


@router.post("/reset-password/verify")
def verify_reset_token(
    payload: ResetTokenVerifyRequest,
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, bool]:
    _get_valid_reset_token(db, payload.token)
    return {"valid": True}


@router.post("/reset-password")
def confirm_reset_password(
    payload: ResetPasswordConfirmRequest,
    db: Session = Depends(get_db),  # noqa: B008
) -> dict[str, str]:
    record = _get_valid_reset_token(db, payload.token)
    user = db.get(User, record.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account is unavailable for password reset.",
        )

    now = datetime.now(UTC)
    user.password_hash = hash_password(payload.new_password)
    record.used_at = now
    db.commit()
    return {"detail": "Password has been reset successfully. You can now sign in."}
