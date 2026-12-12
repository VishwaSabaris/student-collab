# HackMate – Browser Test Report

**Date:** 2026-12-12
**Target:** `http://127.0.0.1:5173` (Vite React) + `http://127.0.0.1:8000` (FastAPI + PostgreSQL 16)

---

## 1. Automated Browser Execution Status
- **Status:** **BLOCKED** (External Environment Limitation)
- **Reason:** The `chrome_devtools` MCP server and browser automation tools are not connected in this environment, so interactive headless/headed Chrome clicks and visual DOM inspections could not be automated.

## 2. Verified Non-Browser Checks
- `npm run lint` (ESLint): **Passed** (0 errors)
- `npm run build` (`tsc -b && vite build`): **Passed** (`dist/` built cleanly)
- Live backend `GET /health` & `GET /health/db`: **Passed** (`{"status":"healthy","database":"connected"}`)
- Live frontend `GET http://127.0.0.1:5173/`: **Passed** (`HTTP 200`)

## 3. Manual Browser Verification Checklist (To Execute Before Pilot)

| Test Case | Workflow | Expected Result | Status |
| --- | --- | --- | --- |
| TC-01 | Register new student & reload (`F5`) | Account + profile + skills saved in PostgreSQL; session persists | Not Executed (no browser MCP) |
| TC-02 | Login, invalid password, logout | Valid login opens Home; invalid shows error; logout clears JWT | Not Executed (no browser MCP) |
| TC-03 | Profile edit + verification badges | Updates persist; LinkedIn shows "LinkedIn profile linked" | Not Executed (no browser MCP) |
| TC-04 | Teammate Matching filters & Invite | Candidates ranked by score with reasons; invite creates notification | Not Executed (no browser MCP) |
| TC-05 | Hackathons filters, Save, Form Team | Filters query API; Save persists; Form Team opens Workspace | Not Executed (no browser MCP) |
| TC-06 | Team Chat & Project Ideas + refresh | Messages & ideas persist in PostgreSQL after refresh | Not Executed (no browser MCP) |
| TC-07 | Two-account Invitation Accept/Reject | Account B accepts/rejects; Account A receives notification | Not Executed (no browser MCP) |
| TC-08 | Community post, reaction, comment | All persist in PostgreSQL; delete restricted to author/admin | Not Executed (no browser MCP) |
| TC-09 | Notifications list, read, preferences | Unread count updates; mark-all-read persists | Not Executed (no browser MCP) |
| TC-10 | Admin dashboard & responsive mobile | Admin routes restricted to `is_admin=true`; no horizontal overflow | Not Executed (no browser MCP) |
