# Design proposal — Ask, Locate, Steps

Status: proposed, awaiting owner yes
Mock: `mock.html` · shots `light.png`, `dark.png`
Date: 2026-11-28

## Objective

Turn the reader from a page viewer with a side form into a study surface where
the page itself is the input: point at a line to ask, locate anything by
reference, walk any verified solution one step at a time, and build a step deck
for the whole book with honest coverage.

## Capability map

| Module id | Responsibility | Depends on |
|---|---|---|
| `textmap` | Per-line text and bbox for a page; overlay aligned to the page image | — |
| `locator` | One command bar resolving page, section, equation, figure or term to a target | `textmap` |
| `ask` | Selection to anchored composer to verified solution or located answer | `textmap`, `locator` |
| `steps` | Step player for one solution | `ask` |
| `stepdeck` | Section and book decks built from worked examples, cached | `textmap`, `steps` |

Build order: `textmap` → `locator` → `ask` → `steps` → `stepdeck`

```mermaid
flowchart LR
  PDF[Source PDF] --> Forge[bookforge]
  Forge --> Index[book.json · text + TOC]
  Forge --> Lines[lines/NNNN.json · line boxes]
  Forge --> PNG[pages/NNNN.png]
  Lines --> Textmap[textmap API]
  Index --> Locator[locator]
  Textmap --> Ask[ask composer]
  Locator --> Ask
  Ask --> Solve[/solve · SymPy / ODE / grade/]
  Solve --> Steps[steps player]
  Lines --> Deck[stepdeck builder]
  Solve --> Deck
  Deck --> DeckFile[steps.json · verified / refused]
  DeckFile --> UI[deck + coverage meters]
```

## Feasibility notes

- `textmap` is forged, not inferred. `bookforge.build_index` gains a
  `page.get_text("dict")` pass and writes `lines/NNNN.json` per page. `book.json`
  keeps its current shape, so the shelf and search stay fast.
- Books forged before this change have no line map. The reader falls back to
  the current paragraph pins and offers "Import the PDF again to enable
  pointing". No silent misalignment.
- The local demo book must be re-forged from its source PDF to show the line
  map. The source is still at
  `/private/var/folders/7c/76yhd2613nn5c9y_h7ksv5vm0000gn/T/opencode/mss-reader-mock/kreyszig.pdf`.
- `stepdeck` reads the line map. An example whose statement does not parse is
  stored as a refusal with its reason; it is never guessed.

## 1. Point — `textmap` + `ask`

- `Point` becomes the default mode; pinning stays available inside it.
- Drag across lines. Every line under the drag takes an accent-soft wash;
  release opens the composer anchored to the last line.
- The composer carries the selected text as a quoted chip, one input, and
  three intents: `Solve`, `Explain`, `Note`.
- `Solve` sends the selected expression to `/solve`; the verified answer
  renders in an anchored callout and the Steps player opens at step 1.
- `Explain` never invents prose. It returns the section lines that define the
  selected terms plus related solved examples, with page pointers. When
  nothing resolves, the refusal is the answer.
- `Note` pins a spot as today, with the selected text attached.
- Keys: `s` solve, `e` explain, `n` note, `Esc` dismiss.

## 2. Locate — `locator`

- `⌘K` or `/` focuses the command bar; the current search input becomes it.
- Deterministic grammar: `p 41` / `page 41`, `§1.3` / `1.3`, `eq 7` / `(7)`,
  `fig 1.2`. Anything else runs the existing full-text search.
- Results read `page · section · snippet`. `↵` jumps and draws a locator ring
  on the matched line for two seconds; `⇧↵` jumps and opens the composer with
  that line selected.
- Resolver is regex plus the existing search endpoint. No model, no network.

## 3. Steps — `steps`

- The answer panel becomes a player: `2 / 4`, claim, check, tool, four-dot
  progress, `Prev` / `Next`, `Show all`.
- `←` / `→` step when the player has focus; `Esc` returns to the list.
- A step can be pinned to its page line, so the walkthrough sits beside the
  equation.
- `Walk through` on any selection solves and opens the player at step 1.

## 4. Whole book — `stepdeck`

- The engine scans each section for explicit worked examples: `EXAMPLE n`
  blocks with a `Solution` heading.
- For each example it extracts the statement's expressions, calls the existing
  solver, and stores either the verified steps or the refusal reason.
- `steps.json` per book, cached beside `book.json`; built lazily per section on
  first open, plus `Build book` with progress and resume.
- The Contents rail gains a coverage meter per section: verified, refused,
  not built.
- A `Deck` tab lists the section's examples as cards
  (`EXAMPLE 2 · 4 steps · verified`), each opening the player.
- Honest coverage is the feature: a refused example shows why, and the section
  total never hides it.

## Data contracts

```
GET  /book/page/{n}/lines?book=...  -> { page, width, height,
                                         lines: [{ id, text, x, y, w, h }] }
GET  /book/locate?q=...&book=...    -> { kind, target, hits }
GET  /book/steps?book=...           -> { sections: [{ id, title, start, end,
                                         verified, refused, pending }] }
GET  /book/steps/{section}?book=... -> { items: [{ id, page, label, statement,
                                         answer, steps, badge, reason }] }
POST /book/steps/build { book, section? } -> { queued, done, total }
```

Types live in `packages/contracts`; Hono proxies each route to the engine.

## Honesty rules

- A verified answer is engine-checked; a refusal is a full answer with a reason.
- `Explain` quotes located lines and points to pages; it never fabricates.
- Coverage counts refusals; no example is marked verified without steps.
- Extraction and solving stay local and free; no paid API.

## Success criteria

- Drag a line, composer opens in one interaction; `Solve` returns a verified
  answer with `step_count`.
- `§1.3` and `p 41` both land on the right page; `eq (7)` highlights the line.
- Player shows one step at a time; `←` / `→` works.
- `Build book` reports per-section verified, refused and pending counts that
  sum to the section's examples.
- Every existing reader behavior still works: pins, notes, solve, progress.

## Out of scope (V1)

- Solving exercises without an explicit `EXAMPLE` marker. Deferred; the
  statement parser is the risk.
- LLM prose explanations. No paid API; Tutor prompt export stays.
- Automatic figure and diagram understanding.

## Open questions

1. Deck scope: explicit worked examples only (recommended) versus every
   end-of-section exercise. The latter needs a statement parser and a much
   larger build.

Build trigger is decided: lazy per section on first open, plus a manual
`Build book` with progress and resume. Automatic build on book open is out.

