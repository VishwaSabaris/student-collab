import os
import smtplib
from email.message import EmailMessage


class EmailConfigurationError(RuntimeError):
    """Raised when SMTP settings are not configured."""


def is_smtp_configured() -> bool:
    return bool(os.getenv("SMTP_HOST", "").strip())


def send_password_reset_email(recipient_email: str, reset_token: str) -> None:
    """Send a password reset email via configured SMTP server."""
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    if not smtp_host:
        raise EmailConfigurationError(
            "SMTP_HOST is not configured. Cannot send password reset email."
        )

    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    smtp_from = os.getenv("SMTP_FROM", smtp_user or "noreply@hackmate.dev").strip()
    use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
    reset_link = f"{frontend_url}/?reset_token={reset_token}"

    msg = EmailMessage()
    msg["Subject"] = "HackMate – Reset Your Password"
    msg["From"] = smtp_from
    msg["To"] = recipient_email
    msg.set_content(
        "Hello,\n\n"
        "You requested a password reset for your HackMate account.\n"
        f"Use the link below to set a new password (valid for 30 minutes):\n\n"
        f"{reset_link}\n\n"
        f"Or enter this reset token in the app: {reset_token}\n\n"
        "If you did not request this, you can safely ignore this email.\n"
    )

    with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
        if use_tls:
            server.starttls()
        if smtp_user and smtp_password:
            server.login(smtp_user, smtp_password)
        server.send_message(msg)


def send_verification_email(recipient_email: str, verification_token: str) -> None:
    """Send a college email verification link via configured SMTP server."""
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    if not smtp_host:
        raise EmailConfigurationError(
            "SMTP_HOST is not configured. Cannot send verification email."
        )

    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    smtp_from = os.getenv("SMTP_FROM", smtp_user or "noreply@hackmate.dev").strip()
    use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
    verify_link = f"{frontend_url}/?verify_email_token={verification_token}"

    msg = EmailMessage()
    msg["Subject"] = "HackMate – Verify Your College Email"
    msg["From"] = smtp_from
    msg["To"] = recipient_email
    msg.set_content(
        "Hello,\n\n"
        "Use the link or token below to verify your college email on HackMate "
        "(valid for 24 hours):\n\n"
        f"{verify_link}\n\n"
        f"Verification token: {verification_token}\n"
    )

    with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
        if use_tls:
            server.starttls()
        if smtp_user and smtp_password:
            server.login(smtp_user, smtp_password)
        server.send_message(msg)
