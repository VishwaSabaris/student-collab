# HackMate — Frontend Interaction & Motion Implementation

**Branch:** `feat/team-collaboration`
**Date:** 2026-12-12

---

## 1. Motion & Interaction Tokens (`frontend/src/HackMateApp.css`)

Centralized CSS custom properties were added to `:root`:

- `--hm-ease: cubic-bezier(0.2, 0, 0, 1)` — responsive LinkedIn-style deceleration curve.
- `--hm-dur-fast: 140ms` — button, icon-button, and nav hover/active transitions.
- `--hm-dur-med: 180ms` — dropdown menu open and card transitions.
- `--hm-dur-modal: 210ms` — modal backdrop and dialog entrance.
- `--hm-focus-ring: 0 0 0 2px #FFFFFF, 0 0 0 4px var(--hm-primary)` (with dark-mode override `#1B1F23` inner ring).

### Interactive States & Reduced Motion

- **Pressed feedback:** `.hm-btn-primary:active:not(:disabled)`, `.hm-btn-secondary:active:not(:disabled)`, `.hm-btn-outline-blue:active:not(:disabled)`, `.hm-btn-danger:active:not(:disabled)` apply `transform: scale(0.985)` for crisp tactile feedback.
- **Disabled states:** Explicit `opacity: 0.58; cursor: not-allowed;` across all button variants.
- **Icon buttons (`.hm-btn-icon`):** 36x36px centered touch/click target with rounded hover background.
- **Semantic list rows (`.hm-list-row-btn`):** Native `<button type="button">` styling replacing clickable `<div>` containers in hackathon lists and recommendations.
- **Reduced motion:** `@media (prefers-reduced-motion: reduce)` collapses transition and animation durations to `0.01ms` and disables keyframe animations.

---

## 2. Shared Interaction Primitives

### `ModalDialog` (`frontend/src/components/ui/ModalDialog.jsx`)
- Semantic `role="dialog"`, `aria-modal="true"`, `aria-labelledby`, and optional `aria-describedby`.
- Closes on `Escape` and backdrop `onMouseDown` (only when the press starts directly on the backdrop, preventing accidental close when dragging text selection out of the dialog).
- Traps `Tab` / `Shift+Tab` focus within the dialog while open.
- Locks `document.body.style.overflow = "hidden"` while mounted.
- Restores focus to the previously active element on close.

### `DropdownMenu` (`frontend/src/components/ui/DropdownMenu.jsx`)
- Trigger button exposes `aria-expanded`, `aria-haspopup="menu"`, and `aria-controls`.
- Supports click-outside (`pointerdown`) and `Escape` dismissal.
- Supports `ArrowDown`, `ArrowUp`, `Home`, and `End` menuitem navigation and returns focus to the trigger on close.
- Viewport-aware alignment (`align="right"` or `"left"`).

### `ToastRegion` (`frontend/src/components/ui/ToastRegion.jsx`)
- Fixed bottom-right `aria-live="polite"` status region displaying success, error, and info toasts with manual dismiss (`hm-btn-icon`).
- Auto-dismisses after 5 seconds in `HackMateApp.jsx`.

### `ConfirmationDialog` (`frontend/src/components/ui/SharedUI.jsx`)
- Built on `ModalDialog`, supporting `destructive` styling and `loading` state (`"Working..."` with disabled actions during async confirmation).

---

## 3. Component & Page Integration

- **`MainNavigation.jsx`:** Added `<a href="#main-content" className="hm-skip-link">Skip to main content</a>`, `aria-current="page"` on active desktop and mobile tabs, `/` global search focus shortcut, and `DropdownMenu` for the `Me` profile menu.
- **`CommunityPanel.jsx`:** Replaced `window.prompt()` post reporting with an accessible `ModalDialog` form (`reportPostId`, `reportReason`), and added per-action loading guards (`submittingPost`, `pendingReactIds`, `submittingReport`).
- **`HackMateApp.jsx`:**
  - Wrapped main views in `<main id="main-content" tabIndex={-1}>`.
  - Synchronized active tab with URL hash (`#home`, `#network`, `#hackathons`, `#workspace`, `#community`, `#notifications`, `#profile`, `#admin`) and `hashchange` listener for browser Back/Forward navigation with scroll-to-top.
  - Replaced `Forgot Password`, `Create Team`, and `Inspect Student` modals with `ModalDialog`, and `handleDeleteTeam` `window.confirm` with `ConfirmationDialog`.
  - Added per-action `pendingActions` loading/disabled states for `join:*`, `save:*`, and `invite:*` buttons.
  - Replaced clickable `<div>` elements in Recommended Hackathons and Hackathon List with `<button type="button" className="hm-list-row-btn">`.
