# Design record — Interface navigation atlas

Status: proposed, awaiting owner yes
Mock: `mock.html` · shots `light.png`, `dark.png`, `index.png`
Date: 2026-11-28
Target: web app, 1440×900, light base with dark variant

## Objective

Show what a user can see and do across the whole app in one place: four
surfaces, their regions and zones, and every verb each zone carries. The mock
is a navigation atlas, not a new UI. It reuses the real tokens and faithful
surface shells so the owner can judge the map against the product.

## Capability map

Counts are derived at render time from one JS data model, never typed into the
chrome.

| Surface | Route | Zones | Verbs |
|---|---|---|---|
| Global chrome | every surface | 5 | 7 |
| Solver | `/solve` | 6 | 6 |
| Reader | `/reader` | 16 | 35 |
| Library | `/library` | 4 | 3 |
| Study | `/study` | 7 | 7 |
| Total | 4 surfaces | 38 | 58 |

Reader zones: Book, Locate, Mode, Pager, Zoom, Theme, Shelf, Contents, Find,
Page, Panels, Study, Steps, Deck, Tutor, Progress.

## Design answers

- **One data model, three views.** `GLOBAL` and `SURFACES` hold every zone
  (`id`, `label`, `region`, `role`, `contents`, `invariant`, `verbs`). Surface
  templates, the Everything index and the bottom readout all render from it.
  A change to a zone's role appears in all three places at once.
- **Zones are clickable, not decorative.** Each zone is a `data-z` region. A
  hover shows its tag; a click fills the readout with role, contents, invariant
  and verbs. The tag is a noun (`Path`, `Editor`, `Answer`), never prose.
- **Everything is the answer to "what can I do".** The index lists all 58
  verbs, grouped by surface, each row naming its zone and jumping to it. The
  global verbs jump to their chrome zone; a surface-name verb also switches
  surface. `E` or `/` opens the index, `T` toggles theme, `1–4` switch surface,
  `Esc` clears selection.
- **No fake success.** A verb click writes `mock trace · <verb>` into the
  readout. It does not pretend to solve, reset or check anything. The atlas
  documents verbs; it does not execute them.
- **Neutral voice and tool density.** Chrome strings are nouns, values or
  ≤2-word commands. 11/12/14px type, 24px rows, 8px gutters, 1px hairlines.
  Layout follows 60/30/10: work, state/controls, chrome.
- **Light base, dark as a variant.** Both shots use the same view and
  interaction, so the theme is proved against the base rather than in
  isolation. Tokens are copied verbatim from
  `packages/design-system/src/tokens.css`; spacing uses `--space-*` only.

## Verification evidence

- Chrome DevTools at 1440×900, page opened from `file://`, console clean
  (zero errors, warnings and issues).
- `E` opens `/everything` with an empty search field: 5 groups, 58 verb rows,
  header `4 surfaces · 38 zones · 58 verbs`.
- Clicking `Reader` in the Global group switches the route to `/reader` and
  renders all 16 reader zones.
- Switching surface clears any selected zone; no highlight leaks between
  surfaces or themes.
- `light.png`, `dark.png` and `index.png` captured from the real browser after
  the final edits.

## Corrections made during verification

- The index originally omitted the 7 global verbs while the header counted
  them. A `Global` group was added and jump targets handle chrome zones.
- Five readonly form fields lacked `id`/`name`; named and labelled.
- `E` used to type `e` into the search field it had just focused; prevented.
- Zone selection persisted across surface switches; cleared in `render()`.

## Out of scope

- No production code. No import, no component, no route change.
- No new tokens, no new verb — the map describes the current app.
- Undo is deleting `docs/mocks/2026-11-28-interface-navigation/`.
