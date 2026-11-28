# Design record — Settings

Status: approved for production 2026-11-29. Owner directive: "solve all the state
stuff … very must be working well" — every visible switch changes real app state.
Mock kept as the approved visual record.
Mock: `mock.html` · shots `light.png`, `dark.png`, `mobile.png`
Date: 2026-11-29 · target: web app, 1440x900 light base, dark variant, 390px fit
Supersedes `docs/mocks/2026-11-29-navigation-settings/` (navigation-only proposal).

## Objective

Owner approved the navigation settings entry, then asked for the ultimate
modular control board: every feature toggleable on/off. Final scope is 96
switches in 10 groups, drawn from the real feature inventory in
`apps/web/src` and the 58-verb / 38-zone navigation atlas. Three accessibility
and honesty rules are locked on and cannot be switched off.

## Groups and what a switch means

- **Workspace (8)** — surface tabs, brand, theme tool, session id persistence,
  safe-area insets, touch targets, reduced motion, keyboard shortcuts.
- **Solver (15)** — problem path, library, editor, Ctrl+Enter, modes, Solve,
  busy state, badge + count, step timeline, refusal reason, show all, check,
  honest empty states, state rail, provenance.
- **Reader page (19) / ask (8) / panels (16)** — every reader tool: shelf and
  import, pager, deep link, zoom, contents, coverage, page image, text fallback,
  line drag, highlight, pinning, dimming, locate, find rail, transcript, show on
  page, composer, quote, intents, explain, refusal, prompts, kinds, solve modes,
  tabs, study panel, notes, spots, steps, deck, tutor and progress.
- **Library (7)** — text filter, topic filter, rows, concept tags, source +
  license, state rail, corpus states.
- **Study (9)** — review, reset, copy context, copy notes, metrics, weak pages,
  annotations, state rail, next page.
- **Chrome & text (7)** — micro labels, heading, expression, helper hint,
  counts, monospace values, toasts.
- **Data (4)** — usage events, learner state, annotations sync, transcript parse.
- **Invariants (3)** — focus ring, honest states, one primary action. Locked on.
- Workspace also holds the four surface rows: grip, name, `Show` checkbox.
  Reorder by drag or `↑`/`↓`; the last visible surface cannot be hidden; hidden
  still resolves by URL with a redirect when the active surface is hidden.
- Footer: `96 / 96 on` count, `Restore defaults`, `Done`. A Theme `Light / Dark`
  control sits above the group list so hiding the header theme tool still
  leaves a way back.

## Surface decisions

- Entry stays `⚙ Settings` beside the theme tool in the header, per the owner's
  placement. The noun always travels with the gear.
- Right-aligned popover, not a modal: the work stays visible. 320px wide,
  `max-height: min(70vh, 560px)`, scrollable body, fixed head and foot.
- Close on `Done`, `×`, outside click or `Escape`; focus returns to the
  Settings button. `aria-expanded` / `aria-controls` mirror the state.
- Monochrome carries the panel; accent marks only the active tool, selected
  segment, drop target and focus. Checkboxes and segmented buttons show the
  value they hold. No helper prose in chrome; the one note under Usage events
  names the data boundary.
- Spacing uses `--space-*` tokens only, so `check-grid` stays green.

## Verified against the mock

- `1440x900`: panel `width:360`, `height:844` — a full-height right drawer;
  96 switches across 10 groups behind one scroll.
- `390x844x2,mobile,touch`: panel width clamps to `100vw - 24px`, still right
  aligned; the filter keeps long group lists reachable.
- Interaction chain: hide Library → `Solver,Reader,Study`; hide active Study →
  active falls back to Solver; `ArrowDown` on the Solver grip →
  `reader,solve,library,study`; Reduced → `data-motion="reduce"`; events off →
  unchecked; New session → id changes; Restore defaults → all four shown,
  default order, motion full, events on, session id unchanged.
- `Escape` → panel hidden, `aria-expanded="false"`, focus back on `#settings`.
- Console: no messages.

## Production architecture

- `apps/web/src/features.ts` owns 96 typed flags, surface order and hidden
  surfaces under one validated `mss.features` key, saved on every change.
- A `v-feature="'<id>'"` directive hides a region when its flag is off;
  behavioral flags guard their handlers in the owning view. Nothing is
  "felt off" — the DOM, the handlers and the persisted state agree.
- `SettingsPanel.vue` is a right drawer with filter, grouped switches, locked
  invariants, surface reorder and Restore defaults; `App.vue` owns the open
  state, outside-click close, Escape and focus return.
- `theme.css` adds the global hidden rule and the reduced-motion override.
- Verify with `pnpm verify`, then capture live light/dark screenshots from the
  running web app before the verdict.

## Owner gate

Owner approved 2026-11-29 with the directive to make the state real. The shots
`light.png`, `dark.png` and `mobile.png` are the approved visual record.
