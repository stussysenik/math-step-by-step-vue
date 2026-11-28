# Design record — Navigation settings

Status: superseded by `docs/mocks/2026-11-29-settings/design.md` (scope expanded
to all local preferences). No production code changed.
Mock: `mock.html` · shots `light.png`, `dark.png`, `mobile.png`
Date: 2026-11-29
Target: web app, 1440x900 light base with dark variant; 390px mobile fit proven

## Objective

Owner asked at `apps/web/src/App.vue:26` for a central control to make the four
surfaces (Solver / Reader / Library / Study) hideable and reorderable, with a
settings entry next to the light/dark toggle. "Enterprise standards" read as:
a real preferences surface with explicit affordances, persisted state, keyboard
access, and no invalid states — not an ad-hoc context menu.

## Design answers

- **Entry beside the theme tool.** `⚙ Settings` sits in the header next to
  `Light`/`Dark`, matching the owner's placement. The gear carries its noun per
  the labelled-density rule in `DESIGN.md`.
- **Popover, not a modal.** Anchored under the header, right-aligned, 288px wide
  (`--rail`), `--surface` on a hairline, no shadow. The work stays visible while
  preferences change. Closes on `Done`, `×`, outside click or `Escape`.
- **One row per surface.** Grip · name · `Show` checkbox, under `SURFACE` / `SHOW`
  column labels. A checkbox shows the value it holds; no toggle prose.
- **Reorder two ways.** Drag the grip for pointer users; focus it and press
  `↑`/`↓` for keyboard users. The hint lives in the tooltip, not in chrome copy.
- **No invalid state.** The last visible surface's checkbox is disabled, so zero
  visible surfaces cannot be produced. `Reset` restores default order and all
  four shown — every state is reversible to factory.
- **Hidden means out of the nav, not out of the app.** Direct URLs keep working,
  so existing Reader deep links (`/reader?page=42`) do not break. If the active
  surface is hidden, the first visible surface becomes active.
- **Local, not synced.** Settings persist in `localStorage` under `mss.surfaces`
  and are validated on load (known ids, no duplicates, at least one visible).
  No account, no server, no schema change.
- **Quiet by default.** Monochrome carries the panel; the accent marks the open
  tool, drop target and focus only. Hidden rows drop to tertiary ink.

## Text decisions

Keep: `Navigation`, `Surface`, `Show`, `Solver`, `Reader`, `Library`, `Study`,
`Reset`, `Done`. All nouns or ≤2-word commands.

Cut: "Drag to reorder" helper line, "Customize your workspace" prose, empty-state
explanation. The grip glyph and column labels carry the meaning.

## Production notes

- New module `apps/web/src/surfaces.ts` owns the order/visibility state, load,
  save and validation — same shape as `session.ts`'s theme ref.
- `App.vue` renders tabs from the ordered visible list and watches for an active
  surface that becomes hidden, then `router.replace`s to the first visible one.
- Popover focus returns to the Settings button on close; `aria-expanded` and
  `aria-controls` mirror the mock.
- Spacing uses `--space-*` tokens only, so `check-grid` stays green.

## Open questions

None blocking. Owner yes against `light.png` / `dark.png` / `mobile.png` is the
gate before production code moves.
