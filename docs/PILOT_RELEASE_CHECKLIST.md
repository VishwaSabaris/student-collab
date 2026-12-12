# HackMate – Pilot Release Checklist

- [x] Core backend APIs implemented & enforced with JWT + ownership/admin authorization
- [x] PostgreSQL schema & Alembic migrations (`upgrade head` / `downgrade base`) verified
- [x] Backend Ruff lint & format checks pass (`103 files`)
- [x] Backend Pytest suite passes (`154 passed`)
- [x] Frontend ESLint & Vite production build pass (`tsc -b && vite build`)
- [x] GitHub Actions CI workflow created (`.github/workflows/ci.yml`)
- [x] Production Dockerfiles & AWS deployment/backup docs created
- [ ] **Blocker 1:** Execute live interactive browser E2E verification (blocked in agent environment due to missing `chrome_devtools` MCP)
- [ ] **Blocker 2:** Configure live `SMTP_*` credentials and verify real password-reset & college-email delivery
- [ ] **Blocker 3:** Configure `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET` for live GitHub OAuth verification
- [ ] **Blocker 4:** Perform a live PostgreSQL backup & restore drill before onboarding pilot students
