# HackMate – Student Collaboration & Hackathon Discovery Platform

HackMate is a full-stack platform for discovering hackathons, finding complementary student teammates, forming squads with 4-quadrant skill-matrix analysis, collaborating in persistent team workspaces, and engaging in a student community.

## Architecture

- **Backend:** FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL 16 (`psycopg`), PyJWT, Argon2 (`pwdlib`)
- **Frontend:** React 19, Vite, TypeScript/JSX (`frontend/src/main.tsx` → `frontend/src/HackMateApp.jsx`)
- **Scrapers:** Devpost & Unstop ingestion (`backend/scrapers/`)

## Database Schema (PostgreSQL + Alembic)

1. `users` – Authentication accounts (`id`, `email`, `password_hash`, `is_active`, `is_admin`)
2. `student_profiles` – 1:1 student profile (`user_id`, `full_name`, `college`, `department`, `year_of_study`, `bio`, `github_url`, `linkedin_url`)
3. `student_skills` – Skills with case-insensitive uniqueness per user (`category`, `proficiency`)
4. `learning_interests` – Topics with case-insensitive uniqueness per user (`status`)
5. `student_projects` – Portfolio projects
6. `hackathons` – Published/draft/archived hackathons with `(platform, source_url)` uniqueness
7. `teams` & `team_members` – Hackathon squads (`max_size` 2–10, `owner_id`, unique `(team_id, user_id)`)
8. `team_invitations` – Persistent invitations with partial unique constraint on pending `(team_id, invitee_id)` and `expires_at`
9. `team_messages` & `project_ideas` – Persistent team chat and project idea tracking
10. `password_reset_tokens` – SHA-256 hashed single-use expiring reset tokens
11. `community_posts` & `community_comments` – Community forum with admin moderation (`is_hidden`)

## API Endpoints Summary

- **Auth:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `POST /api/v1/auth/forgot-password`, `POST /api/v1/auth/reset-password/verify`, `POST /api/v1/auth/reset-password`
- **Profiles & Portfolio:** `/api/v1/profiles`, `/api/v1/skills`, `/api/v1/learning-interests`, `/api/v1/projects`, `GET /api/v1/students`
- **Hackathons:** `GET /api/v1/hackathons`, plus admin CRUD (`/publish`, `/archive`)
- **Teams & Workspace:** `/api/v1/teams` (CRUD, `/join`, `/leave`), `/api/v1/teams/{team_id}/messages`, `/api/v1/teams/{team_id}/ideas`
- **Invitations:** `POST /api/v1/invitations`, `GET /api/v1/invitations/received`, `GET /api/v1/invitations/sent`, `POST /api/v1/invitations/{id}/accept|reject|cancel`
- **Community:** `/api/v1/community/posts`, `/api/v1/community/posts/{id}/comments`, `/api/v1/community/comments/{id}`
- **Admin:** `GET /api/v1/admin/stats`, `GET/PATCH /api/v1/admin/users`, `GET /api/v1/admin/hackathons`, `GET /api/v1/admin/community/posts`, `PATCH /api/v1/admin/community/posts/{id}/moderate`

## Local Development Setup

1. Copy `.env.example` to `.env` and fill in `POSTGRES_*`, `JWT_SECRET` (32+ chars), and optional `SMTP_*` values.
2. Start PostgreSQL:
   ```bash
   docker compose up -d postgres
   ```
3. Run Alembic migrations:
   ```bash
   backend/.venv/bin/alembic upgrade head
   ```
4. Start the FastAPI backend:
   ```bash
   cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000
   ```
5. Start the Vite frontend:
   ```bash
   cd frontend && npm install && npm run dev
   ```

## Verification Commands

Backend:
```bash
cd backend
.venv/bin/ruff check app migrations tests
.venv/bin/ruff format --check app migrations tests
.venv/bin/pytest -q
```

Frontend:
```bash
cd frontend
npm run lint
npm run build
```

## Deployment Notes

- Set `DATABASE_URL` (e.g. `postgresql+psycopg://...`) in cloud environments if not using individual `POSTGRES_*` variables.
- Set `JWT_SECRET`, `CORS_ORIGINS`, `FRONTEND_URL`, and `SMTP_*` environment variables.
- Build the frontend with `npm run build` (`frontend/dist`) and run the backend with `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
