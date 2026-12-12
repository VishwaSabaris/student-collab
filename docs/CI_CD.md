# HackMate – CI/CD Documentation

**Workflow File:** `.github/workflows/ci.yml`

## 1. Automated Checks
- **Backend Job (`backend`)**:
  - Spins up a `postgres:16` service container (`student_collab_test` on port `5433`).
  - Runs `ruff check app migrations tests`.
  - Runs `ruff format --check app migrations tests`.
  - Runs `pytest -q` (unit, PostgreSQL persistence, concurrency, and Alembic upgrade/downgrade tests).
- **Frontend Job (`frontend`)**:
  - Installs dependencies via `npm ci`.
  - Runs `npm run lint` (ESLint).
  - Runs `npm run build` (`tsc -b && vite build`).

## 2. Recommended GitHub Branch Protection (`main` / `chore/project-foundation`)
- Require pull request reviews before merging (at least 1 approval).
- Require status checks to pass before merging:
  - `Backend Lint, Format & Pytest`
  - `Frontend Lint & Production Build`
- Disallow force-pushes and branch deletions.
- Do not enable automatic production deployment without explicit release approval.
