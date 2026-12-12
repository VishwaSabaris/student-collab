# HackMate — Keyboard & Accessibility Reference

**Branch:** `feat/team-collaboration`
**Date:** 2026-12-12

---

## 1. Global Keyboard Shortcuts & Landmarks

| Shortcut / Control | Behavior | Scope |
|---|---|---|
| `Tab` (first press) | Reveals **Skip to main content** link (`#main-content`) | Global |
| `/` | Focuses the top navigation search input (ignored when typing in `input`, `textarea`, `select`, or `contentEditable`) | Authenticated views |
| `Escape` | Closes the active `ModalDialog`, `ConfirmationDialog`, or `DropdownMenu` and restores focus to the trigger | Global |
| `ArrowDown` / `ArrowUp` | Moves focus between items inside an open `DropdownMenu` | `DropdownMenu` |
| `Home` / `End` | Jumps to first / last item inside an open `DropdownMenu` | `DropdownMenu` |
| `Tab` / `Shift+Tab` | Cycles focus strictly within an open `ModalDialog` (focus trap) | `ModalDialog` |
| Browser Back / Forward | Navigates between `#home`, `#network`, `#hackathons`, `#workspace`, `#community`, `#notifications`, `#profile`, `#admin` | Authenticated views |

---

## 2. Semantic HTML & ARIA Improvements

1. **Skip Link & Landmark:** `MainNavigation.jsx` renders `<a href="#main-content" className="hm-skip-link">Skip to main content</a>` targeting `<main id="main-content" tabIndex={-1}>` in `HackMateApp.jsx`.
2. **Active Navigation State:** Desktop and mobile navigation buttons set `aria-current="page"` when active.
3. **Interactive Elements:** Clickable `<div>` containers in Hackathon recommendations and the Hackathon list were converted to native `<button type="button" className="hm-list-row-btn">` with `aria-current="true"` on the selected hackathon.
4. **Visible Focus Ring:** `:focus-visible` outlines (`box-shadow: var(--hm-focus-ring)`) are applied consistently across buttons, links, inputs, selects, textareas, and menu items without showing focus rings on mouse clicks.
5. **Accessible Modals:** `ModalDialog` provides `role="dialog"`, `aria-modal="true"`, `aria-labelledby`, body scroll lock, focus trapping, and focus restoration.
6. **Live Regions:** `ToastRegion` uses `aria-live="polite"` and `aria-atomic="false"` so async action feedback is announced to assistive technologies.
7. **Reduced Motion:** `@media (prefers-reduced-motion: reduce)` disables animations and transitions for motion-sensitive users.
