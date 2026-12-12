# HackMate – Frontend Interaction, Motion & Accessibility Audit

**Audit Date:** 2026-12-12
**Scope:** `HackMateApp.jsx`, `HackMateApp.css`, `MainNavigation.jsx`, `SharedUI.jsx`, `ProfilePanel.jsx`, `CommunityPanel.jsx`, `NotificationsPanel.jsx`, `AdminPanel.jsx`

---

## 1. Findings

| # | Category | Component / Location | Finding | Root Cause |
| --- | --- | --- | --- | --- |
| 1 | Semantic HTML & Keyboard | `HackMateApp.jsx` (Recommended hackathons & Hackathon list items) | Clickable `<div>` cards with `onClick={() => setSelectedHackathon(...)}` cannot be focused or activated via keyboard (`Tab` / `Enter` / `Space`). | Generic `<div>` used instead of `<button>` or semantic interactive row. |
| 2 | Dropdowns & Popovers | `MainNavigation.jsx` (`Me ▾` profile menu) | Profile dropdown does not close on outside click or `Escape`, has no Arrow/Home/End keyboard navigation, and does not restore focus to the trigger button. | Boolean state `profileMenuOpen` with no outside-click/Escape listener or menu focus management. |
| 3 | Modals & Dialogs | `HackMateApp.jsx` (Forgot Password, Form Team, Inspect Student), `SharedUI.jsx` (`ConfirmationDialog`) | Modals lack `Escape` key handling, backdrop click-to-close, focus trap, body scroll lock, `role="dialog"`, `aria-modal="true"`, and focus restoration to the trigger element. | Raw `<div className="hm-modal-overlay">` wrappers duplicated across views. |
| 4 | Button States & Duplicate Submissions | `HackMateApp.jsx`, `CommunityPanel.jsx`, `ProfilePanel.jsx`, `AdminPanel.jsx` | Action buttons (Invite, Save Hackathon, Join/Leave/Delete Team, React, Mark Read, Create Post/Idea) lack per-item loading/disabled states and `:active` pressed feedback, allowing accidental double-clicks. | Missing per-item pending state tracking (`pendingActions`) and `:active` / `:focus-visible` CSS rules. |
| 5 | Motion & Reduced Motion | `HackMateApp.css` | Missing centralized motion tokens (`cubic-bezier(0.2, 0, 0, 1)`), subtle modal/dropdown/toast transitions, and `@media (prefers-reduced-motion: reduce)`. | Static CSS rules without motion variables or reduced-motion media query. |
| 6 | Keyboard Shortcuts & Skip Link | `MainNavigation.jsx`, `HackMateApp.jsx` | No skip-to-content link (`#main-content`) and no `/` shortcut to focus the global search bar. | Missing skip link and global search ref shortcut. |
| 7 | Performance & Debouncing | `HackMateApp.jsx` | Typing in hackathon/matching filter inputs triggers immediate `useEffect` API calls on every keystroke; `AdminPanel`, `ProfilePanel`, and `NotificationsPanel` are eagerly bundled. | No input debouncing and no `React.lazy` code splitting for secondary panels. |
| 8 | Browser History & Scroll | `HackMateApp.jsx` | Switching tabs updates React state only; browser Back/Forward buttons do not navigate between tabs and scroll position is not reset on tab change. | Missing URL hash sync (`window.location.hash` + `hashchange` listener). |
| 9 | Destructive Confirmations & Feedback | `HackMateApp.jsx`, `CommunityPanel.jsx` | Deleting a team/idea/post executes immediately without confirmation, and `CommunityPanel` uses blocking `window.prompt()` for reporting a post. | Missing `ConfirmationDialog` and accessible report modal; status banners lack `aria-live="polite"` toast behavior. |

---

## 2. Implementation Sequence
1. Centralize motion tokens, `:focus-visible`, `:active`, `.hm-btn-icon`, `.hm-skip-link`, `.hm-toast`, and `@media (prefers-reduced-motion: reduce)` in `HackMateApp.css`.
2. Build reusable `ModalDialog.jsx`, `DropdownMenu.jsx`, and `ToastBanner` in `frontend/src/components/ui/`.
3. Upgrade `MainNavigation.jsx` (uses `DropdownMenu`, `/` search shortcut, skip link) and `SharedUI.jsx`.
4. Upgrade `HackMateApp.jsx`, `ProfilePanel.jsx`, `CommunityPanel.jsx`, `NotificationsPanel.jsx`, and `AdminPanel.jsx` with semantic interactive elements, `ModalDialog`, `ConfirmationDialog`, per-action loading states, debounced search, `React.lazy` panels, and hash-based navigation.
5. Add automated Vitest/Node unit tests (or lightweight DOM/interaction tests) if supported without heavy dependencies, plus run `npm run lint`, `npm run build`, `ruff`, and `pytest -q`.
