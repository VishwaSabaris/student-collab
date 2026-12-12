# HackMate – Repository Audit & Implementation Plan

**Audit Date:** 2026-12-12
**Branch:** `feat/team-collaboration`
**Frontend Entry Point:** `frontend/src/main.tsx` → `frontend/src/HackMateApp.jsx`
**Backend Entry Point:** `backend/app/main.py`
**Alembic Head:** `c7035d628611`

---

## 1. Existing Architecture

- **Backend (`backend/app/`)**: FastAPI + SQLAlchemy 2.0 + Pydantic v2 + PostgreSQL 16 (`psycopg`) + Alembic. Auth uses Argon2 (`pwdlib`) and HS256 JWT (`PyJWT`).
- **Frontend (`frontend/src/`)**: React 19 + Vite 8 + TypeScript/JSX. Uses `frontend/src/api.js` (`apiRequest`) and modular panels (`ProfilePanel.jsx`, `CommunityPanel.jsx`, `AdminPanel.jsx`) orchestrated by `HackMateApp.jsx`.
- **Scrapers (`backend/scrapers/`)**: Devpost & Unstop ingestion into `hackathons` table.

---

## 2. Existing Database Models & Endpoints

| Model / Table | Router | Implemented Endpoints |
| --- | --- | --- |
| `users` (`User`) | `auth.py`, `admin.py` | `/api/v1/auth/register`, `/login`, `/me`, `/forgot-password`, `/reset-password/verify`, `/reset-password` |
| `student_profiles` (`StudentProfile`) | `profiles.py` | `POST /api/v1/profiles`, `GET/PUT /api/v1/profiles/{user_id}` |
| `student_skills` (`StudentSkill`) | `skills.py` | `GET/POST /api/v1/skills`, `PATCH/DELETE /api/v1/skills/{id}` |
| `learning_interests` (`LearningInterest`) | `learning_interests.py` | `GET/POST /api/v1/learning-interests`, `PATCH/DELETE /api/v1/learning-interests/{id}` |
| `student_projects` (`StudentProject`) | `projects.py` | `GET/POST /api/v1/projects`, `GET/PATCH/DELETE /api/v1/projects/{id}` |
| `hackathons` (`Hackathon`) | `hackathons.py` | `GET /api/v1/hackathons`, admin `POST`, `PATCH`, `/publish`, `/archive`, `DELETE` |
| `teams`, `team_members` | `teams.py` | `GET/POST /api/v1/teams`, `GET/PATCH/DELETE /api/v1/teams/{id}`, `/join`, `/leave` |
| `team_invitations` | `invitations.py` | `POST /api/v1/invitations`, `/received`, `/sent`, `/accept`, `/reject`, `/cancel` |
| `team_messages`, `project_ideas` | `team_workspace.py` | `GET/POST /api/v1/teams/{id}/messages`, `GET/POST/PATCH/DELETE /api/v1/teams/{id}/ideas` |
| `password_reset_tokens` | `auth.py` | SHA-256 hashed single-use expiring tokens |
| `community_posts`, `community_comments` | `community.py` | `GET/POST/PATCH/DELETE /api/v1/community/posts`, `/comments` |

---

## 3. Gaps & Enhancement Scope (Phases 2–17)

1. **UI/UX Design System (Phase 2)**: Current `HackMateApp.jsx` uses inline style objects (`getStyles(theme)`) with dark-purple defaults and lacks a unified CSS-variable design system (`#0A66C2` primary blue, `#174EA6`, `#6C63FF`, `#F4F7FB` light / complementary dark mode), responsive mobile navigation, and reusable shared components (`MainNavigation`, `SkillBadge`, `CompatibilityScore`, `EmptyState`, `LoadingSkeleton`, `Pagination`, etc.).
2. **Intelligent Teammate Matching (Phase 3)**: Current match score is a client-side heuristic (`calculateMatchScore`). Needs a real backend matching engine with 35/25/15/15/10 weighted factors, missing-skill gap analysis, domain/department/skill filtering, and explainable recommendation reasons.
3. **Persistent Notifications (Phase 4)**: No `notifications` table or notification preferences exist yet. Needs PostgreSQL `notifications` + `notification_preferences`, event triggers (invites, team updates, messages, comments, reactions), unread counts, mark-as-read, pagination, and scheduled deadline reminder job.
4. **Verified Student Profiles (Phase 5)**: Profiles currently lack headline, photo/cover URLs, certifications, achievements, hackathon participation, and genuine verification states (college email OTP/token verification, GitHub OAuth ownership verification, LinkedIn linked status, and admin identity review).
5. **Advanced Hackathon Discovery (Phase 6)**: Missing `saved_hackathons` table, domain/category/eligibility filters, personalized hackathon recommendations, deadline countdowns, and hackathon detail view.
6. **Community & Networking (Phase 7)**: Missing post reactions (`community_reactions`), content reporting (`community_reports`), richer author/profile links, and polished feed cards.
7. **Security, CI/CD, AWS Readiness & Pilot Docs (Phases 8–17)**: `.github/workflows/backend-ci.yml` only tests backend with `PYTEST_DISABLE_PLUGIN_AUTOLOAD` and lacks PostgreSQL service container + frontend CI. Needs production `Dockerfile`s, `docs/SECURITY_AUDIT.md`, `docs/BROWSER_TEST_REPORT.md`, `docs/EMAIL_VERIFICATION_REPORT.md`, `docs/CI_CD.md`, `docs/BACKUP_AND_RECOVERY.md`, `docs/ADMIN_GUIDE.md`, `docs/STUDENT_ONBOARDING.md`, `docs/ENVIRONMENT_CONFIGURATION.md`, and `docs/PILOT_RELEASE_CHECKLIST.md`.
