# HackMate – Email & SMTP Verification Report

**Date:** 2026-12-12
**Components:** `backend/app/services/email_service.py`, `backend/app/routers/auth.py`, `backend/app/routers/verification.py`

---

## 1. Configuration & Implementation
- **Environment Variables:** `SMTP_HOST`, `SMTP_PORT` (default `587`), `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_USE_TLS` (`true`), `FRONTEND_URL`.
- **Password Reset Flow:** `POST /api/v1/auth/forgot-password` generates a 32-byte URL-safe token (`secrets.token_urlsafe(32)`), stores only its SHA-256 hash in `password_reset_tokens` (30-minute TTL), invalidates prior unused tokens, enforces rate limiting (`5 req / 15 min`), and returns a non-enumerating response.
- **College Email Verification Flow:** `POST /api/v1/verification/email/request` generates a 24-hour token stored as SHA-256 hash in `email_verification_tokens`.
- **Missing SMTP Behavior:** Returns HTTP 503 (`"SMTP is not configured"`) without faking delivery.

## 2. Automated (Mocked SMTP) Test Results
- `tests/test_password_reset.py`: **Passed** (token hashing, verification, password update, reuse prevention, expiry rejection, non-enumerating response, rate limit 429).
- `tests/test_verification.py`: **Passed** (college email verification token issuance, confirmation, reuse prevention).

## 3. Real SMTP Delivery Verification
- **Status:** **BLOCKED / NOT VERIFIED**
- **Reason:** No live SMTP credentials (`SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`) or authorized test mailbox are configured in `.env`.
- **Required Action:** Configure real SMTP credentials (e.g., AWS SES, Mailtrap, or institutional SMTP relay) in `.env` and test `POST /api/v1/auth/forgot-password` and `POST /api/v1/verification/email/request` against a controlled test inbox.
