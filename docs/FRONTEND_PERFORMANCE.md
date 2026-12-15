# HackMate — Frontend Performance & Optimization Notes

**Branch:** `feat/team-collaboration`
**Date:** 2026-12-12

---

## 1. Code Splitting (`React.lazy` + `Suspense`)

Heavy secondary panels in `frontend/src/HackMateApp.jsx` are lazy-loaded on demand instead of inflating the initial bundle:

- `AdminPanel`
- `NotificationsPanel`
- `ProfilePanel`

Verified Vite production build chunk output (`npm run build`):
- `dist/assets/NotificationsPanel-DjgJZgcu.js` — `5.07 kB` (gzip `1.96 kB`)
- `dist/assets/AdminPanel-Djkn-3OT.js` — `9.07 kB` (gzip `2.26 kB`)
- `dist/assets/ProfilePanel-C8bi001t.js` — `20.39 kB` (gzip `4.89 kB`)
- `dist/assets/index-DW3S4xkb.js` — `306.64 kB` (gzip `90.16 kB`)
- `dist/assets/index-kED8DM2f.css` — `11.93 kB` (gzip `3.03 kB`)

---

## 2. Debounced Search & Filter Requests

In `frontend/src/HackMateApp.jsx`, hackathon and teammate matching filter state (`hackFilters`, `matchFilters`) is debounced with a `220ms` timer before triggering `api.getHackathons(...)` and `api.getTeammateMatches(...)` requests, preventing redundant API calls on every keystroke.

---

## 3. Duplicate Submission & Re-render Guards

- **In-flight action tracking:** `pendingActions` (`join:*`, `save:*`, `invite:*`) in `HackMateApp.jsx` and `submittingPost`, `pendingReactIds`, `submittingReport` in `CommunityPanel.jsx` disable buttons during active requests to prevent duplicate API calls.
- **Event listener hygiene:** Global `keydown` (`Escape`, `/`) and `pointerdown` listeners in `ModalDialog`, `DropdownMenu`, `MainNavigation`, and `hashchange` in `HackMateApp` are properly cleaned up in `useEffect` return functions.
- **GPU-friendly transitions:** Motion tokens animate `opacity`, `transform`, `background-color`, and `border-color` without triggering layout reflows.
