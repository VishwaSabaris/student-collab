# Student Collab (HackMate) — Repository Audit

**Branch:** `feature/frontend-hackmate` (at `1120ad1`)
**Date:** 2026-12-15

---

## 1. Existing Architecture

### Backend (`backend/`)
- **Framework:** FastAPI (`app/main.py`) with 15 REST routers (`/api/v1/auth`, `/api/v1/profiles`, `/api/v1/skills`, `/api/v1/learning-interests`, `/api/v1/projects`, `/api/v1/students`, `/api/v1/hackathons`, `/api/v1/teams`, `/api/v1/teams/{id}/messages`, `/api/v1/teams/{id}/ideas`, `/api/v1/invitations`, `/api/v1/matching`, `/api/v1/notifications`, `/api/v1/community`, `/api/v1/admin`, `/api/v1/verification`).
- **Database:** PostgreSQL 16 via SQLAlchemy 2.0 + Alembic (`15` migration revisions in `backend/migrations/versions/`).
- **Auth & Security:** Argon2 password hashing (`pwdlib[argon2]`), JWT (`PyJWT[crypto]`), SHA-256 hashed password reset tokens & email verification tokens with TTL & rate limiting, GitHub OAuth state validation, and backend `is_admin` enforcement.
- **Health:** `GET /health` and `GET /health/db`.

### Frontend (`frontend/`)
- **Framework:** React 19 + Vite 8 + TypeScript/JSX (`frontend/src/main.tsx` → `HackMateApp.jsx`).
- **Components:** `MainNavigation.jsx`, `SharedUI.jsx`, `ModalDialog.jsx`, `DropdownMenu.jsx`, `ToastRegion.jsx`, `ProfilePanel.jsx`, `CommunityPanel.jsx`, `NotificationsPanel.jsx`, `AdminPanel.jsx`.
- **Styling:** `HackMateApp.css` + `HackMateTheme.css` (violet theme added in `206c113`) + `index.css`.

---

## 2. Baseline Verification Results (Pre-Edit)

| Check | Command | Status | Details |
|---|---|---|---|
| Backend Lint & Format | `.venv/bin/ruff check app migrations tests && .venv/bin/ruff format --check app migrations tests` | PASS | `All checks passed!`, `103 files already formatted` |
| Backend Tests | `.venv/bin/pytest -q` | PASS | `154 passed, 3 warnings in 15.00s` |
| Frontend Lint | `npm run lint` | PASS | `0` errors |
| Frontend Build | `npm run build` | PASS (with PostCSS warning) | `@import` order warning in `HackMateTheme.css` |

---

## 3. Gaps & Issues Identified

1. **Strict Black-and-White Design Requirement (CRITICAL):**
   - `frontend/src/main.tsx` currently imports `HackMateTheme.css` (a violet theme with colored gradients and `@import` order warning).
   - `frontend/src/HackMateApp.css` uses LinkedIn blue (`#0A66C2`), warm grey (`#F3F2EF`), green (`#057642`), red (`#CC1016`), orange (`#B24020`), and `[data-theme="dark"]` dark mode variables.
   - `HackMateApp.jsx` maintains `theme` state in `localStorage` and sets `data-theme`, and `MainNavigation.jsx` renders Light/Dark Mode toggle controls.
   - `ProfilePanel.jsx` and `HackMateApp.jsx` contain inline colored styles (`#0A66C2`, `#003B73`, `#057642`, `#B24020`, `linear-gradient(...)`).
2. **All Core Full-Stack Features Present:**
   - Auth, JWT, forgot/reset password, email verification, GitHub OAuth, profiles, skills, projects, learning interests, student discovery, teammate matching, hackathons + Devpost ingestion, saved hackathons, teams, invitations, team chat, project ideas, community posts/comments/reactions/reports, notifications, and admin controls are all implemented and backed by PostgreSQL.

---

## 4. Recommended Execution Sequence

1. Remove `HackMateTheme.css` import and all dark/light theme switching logic.
2. Convert `HackMateApp.css`, `index.css`, `HackMateApp.jsx`, `MainNavigation.jsx`, `ProfilePanel.jsx`, `SharedUI.jsx`, `CommunityPanel.jsx`, `NotificationsPanel.jsx`, `AdminPanel.jsx`, `ModalDialog.jsx`, `DropdownMenu.jsx`, and `ToastRegion.jsx` to a strict, high-contrast **black-and-white monochrome** design system (`#FFFFFF` background, `#000000` text and primary buttons, `#FFFFFF` secondary buttons with `#000000`/`#D4D4D4` borders, neutral grey dividers/borders, no colored accents or gradients).
3. Re-verify `npm run lint`, `npm run build`, `ruff`, and `pytest -v`.
4. Generate `docs/QA_REPORT.md` and update `README.md` / `.env.example` check.
