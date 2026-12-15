# HackMate – Security Audit Report

**Audit Date:** 2026-12-12
**Scope:** FastAPI backend, PostgreSQL schema, React frontend, Docker & Git history

---

## 1. Authentication & Session Handling
- **Password Hashing:** Argon2 via `pwdlib.PasswordHash.recommended()` (`backend/app/core/security.py`).
- **JWT Signing:** HS256 via `PyJWT`, requiring `JWT_SECRET` ≥ 32 characters in `backend/app/core/config.py`. Tokens expire after 30 minutes (`expires_minutes=30`).
- **Inactive Users:** `get_current_user` (`backend/app/core/dependencies.py`) checks `user.is_active` on every request and rejects inactive accounts with HTTP 401.

## 2. Authorization & IDOR Prevention
- **Profiles / Skills / Projects / Interests:** Enforced by `user_id == current_user.id` in `profiles.py`, `skills.py`, `projects.py`, `learning_interests.py`.
- **Teams & Workspace:** Team updates/deletes require `team.owner_id == current_user.id`. Team chat and project ideas enforce `TeamMember` membership (`_require_team_member`). Idea edits/deletes require creator or team owner.
- **Invitations:** Accept/reject require `invitee_id == current_user.id`; cancel requires `inviter_id == current_user.id` or `team.owner_id == current_user.id`.
- **Notifications:** `mark_notification_read` enforces `recipient_id == current_user.id`.
- **Admin Endpoints:** All `/api/v1/admin/*` and hackathon mutation endpoints enforce `Depends(get_current_admin)`. Self-deactivation and self-demotion are blocked (HTTP 409).

## 3. Password Reset & Email Verification Security
- Tokens generated via `secrets.token_urlsafe(32)`.
- Only SHA-256 hex digests (`token_hash`) are stored in `password_reset_tokens` and `email_verification_tokens`.
- Single-use enforcement (`used_at` timestamp), expiration (`30 min` reset, `24 hr` email verify), prior-token invalidation, sliding-window rate limiting (`5 requests / 15 min`), and non-enumerating responses on `/forgot-password`.

## 4. Database, API & Secrets Review
- **SQL Injection:** All queries use SQLAlchemy 2.0 ORM / parameterized statements.
- **Concurrency:** Team joins and invitation acceptances use `SELECT ... FOR UPDATE` row locks + PostgreSQL unique constraints (`uq_team_members_team_user`, `uq_team_invitations_pending`).
- **CORS:** Configured via `CORS_ORIGINS` env var in `backend/app/main.py`.
- **Git History:** `git ls-files .env*` and `git log --all -- .env` confirm `.env` has never been committed.

## 5. Findings & Recommendations

| Severity | Component | Description | Status |
| --- | --- | --- | --- |
| Medium | `auth.py` / `verification.py` | Rate limiter uses in-memory `defaultdict(list)`, which does not share state across multiple Uvicorn/ECS workers. | Documented; move to Redis/ALB WAF before multi-instance production scaling. |
| Low | `main.py` | No security response headers middleware (`X-Content-Type-Options`, `X-Frame-Options`, HSTS) at FastAPI layer; rely on ALB/CloudFront in AWS. | Documented in AWS deployment guide. |
| Low | `HackMateApp.jsx` | JWT stored in `localStorage` (`hm_token`), standard for SPA bearer auth; ensure strict CSP & XSS hygiene. | Documented. |
