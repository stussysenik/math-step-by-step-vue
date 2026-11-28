# Design record — Navigation atlas, calm

Status: proposed, awaiting owner yes
Mock: `mock.html` · shots `light.png`, `everything.png`, `zone.png`, `dark.png`
Date: 2026-11-28
Target: web app, 1440×900, light base with dark variant
Before: `docs/mocks/2026-11-28-interface-navigation/`

## Objective

Owner said the first atlas had too much clutter. Rebuild the same information
map around three rules: constrained todo, Scandinavian visual language, Apple
HIG clarity. Keep every fact from the before mock — 4 surfaces, 38 zones, 58
verbs — and remove the chrome that did not carry a fact.

The deliverable is a calm information map, not a pixel-faithful shell. It shows
what exists and what each thing is for. It does not restyle the real screens.

## Design answers

- **Constrained todo.** One primary action per surface: `Solve`, `Read`,
  `Find`, `Review`. Every other verb sits behind progressive disclosure — a
  zone row opens to its `Contains`, `Invariant` and verbs; `Everything` holds
  all 58 in one searchable index. A verb writes only `Trace <verb>`; the mock
  never fakes a solve, reset or check.
- **Scandinavian.** Neutral OKLCH paper and ink, one muted cool accent for
  state and action, whitespace and 1px hairlines instead of cards and borders,
  system UI font, 1.5 body line-height, 4px-grid spacing tokens. Monochrome
  carries the surface; colour marks the action.
- **Apple HIG clarity.** A noun title, one descriptive line, one command.
  Structure answers the questions prose was answering. Zone rows are labels
  plus roles, never paragraphs. Focus ring is visible. Light is the base;
  dark is proved against the same view and interaction.
- **Density follows the tool.** 11px section labels, 12px secondary text,
  14px body, 32px title. 60/30/10: the zone map, the one action, the state.

## Capability map

Counts derive at render time from `GLOBAL` and `SURFACES`; nothing load-bearing
is typed into the chrome.

| Surface | Route | Zones | Verbs |
|---|---|---|---|
| Global chrome | every surface | 5 | 7 |
| Solver | `/solve` | 6 | 6 |
| Reader | `/reader` | 16 | 35 |
| Library | `/library` | 4 | 3 |
| Study | `/study` | 7 | 7 |
| Total | 4 surfaces | 38 | 58 |

## Text decisions

The user asked which text stays and which goes. Exact strings below.

### Keep

| Text | Why |
|---|---|
| `math-step-by-step` | Product name; answers "what is this" once |
| `Solver`, `Reader`, `Library`, `Study` | Surface names and the four routes; navigation nouns |
| One summary line per surface | One sentence of orientation under each title, such as `One verified answer per claim, with steps and a self-check` |
| `Solve`, `Read`, `Find`, `Review` | The single primary action on each surface; ≤2-word commands |
| `Zones` + count | A value, not prose; tells the size of the map |
| Region labels `Controls`, `Work`, `State`, `Reader bar`, `Rail` | Group the 38 zones without cards |
| Zone names and verb names | `Problem`, `Answer`, `Locate`, `Solve`, `Check`, `Copy context` — the real vocabulary of the product |
| Zone role beside the name | `Claim input`, `Verified answer`, `Self-check` — tells what the noun does |
| `Contains`, `Invariant` | The two honest facts behind a zone, revealed on click |
| `Everything` | The answer to "what can I do" across all surfaces |
| `Search` | The only input placeholder in the index |
| `4 surfaces · 38 zones · 58 verbs` | Derived count; the scope of the map |
| `Light` / `Dark` | The button shows the value it holds, not a `Theme` label |
| `Trace <verb>` | Honest state: what the last click meant, `—` when nothing clicked |

### Cut

| Text from the before mock | Why |
|---|---|
| `Session 4f2a91c0` chip in global chrome | Fake identity in a navigation surface; a value with no source |
| `every verb · jump to its zone` under `Everything` | Helper prose; the count and the rows already say it |
| `Go →` on every index row | Decoration; each row is already a button |
| `mock trace · <verb>` readout prefix | Self-referential caveat in the chrome; `Trace` alone is honest |
| `—` micro-labels on empty row values | Placeholder noise; empty zones render no value |
| Hover tags injected into empty spans | Labels repeated from the row name; no new fact |
| Repeated `micro` status lines and demo badges | Decorative state on a static map |
| Faithful shell fields, chips and readonly inputs | Pixel detail that is not part of the navigation question |

## Verification evidence

- Chrome DevTools at 1440×900, page opened from `file://`, console clean —
  zero errors, warnings and issues after every interaction.
- Initial view: Solver, 6 zones, one `Solve` action, no cards.
- `e` opens Everything: 5 groups, 58 verb rows, header
  `4 surfaces · 38 zones · 58 verbs` (Global 7, Solver 6, Reader 35,
  Library 3, Study 7).
- Search `solve` filters to 3 rows across Global, Solver and Reader.
- Clicking `Solve Problem` switches to Solver with `Problem` expanded:
  `Contains`, `Invariant`, `clearest`, `fastest`, `Solve`.
- Clicking `fastest` sets Trace to `fastest`; `t` sets `data-theme="dark"`;
  `2` switches to Reader with 16 zones; `Escape` returns to Solver.
- `light.png`, `everything.png`, `zone.png`, `dark.png` captured from the
  real browser after the final edit and reviewed as images.

## Corrections made during verification

- Group headings rendered `1 VERBS` for a single row; now singular or plural
  from `rows.length`.

## Trade-offs and out of scope

- The mock uses local OKLCH tokens, not `packages/design-system/src/tokens.css`.
  Reconciling tokens is production work and needs a separate yes.
- No production code, no import, no component, no route change, no new verb.
- No push, PR or reviewer reply — publishing stays owner-gated.
- Undo is deleting `docs/mocks/2026-11-28-navigation-atlas-calm/`.
