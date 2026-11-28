# Design record — transcript `Show on page`

Status: approved for production; owner directed a redesign and direct-to-Vue
implementation 2026-11-28 — no mock approval round
Date: 2026-11-28
Target: web app Reader, 1440x900, light base with dark variant
Superseded: `mock.html`, `light.png`, `dark.png` kept as history only. The mock
showed an always-visible `↗` on every ref; the redesign below replaces that.

## Core task

From a transcript line, see that line in the printed page. One action. No model
call, no new data shape — `SourceEntry.id` is already the first line's id.

## UI State Matrix — written before any Vue

| State | What the reader sees |
|---|---|
| Empty | No parsed lines → no refs; existing `Transcript unavailable` message stands |
| Loading | `Loading page`; refs not rendered yet |
| Ideal | 24 `SOURCE` refs; click one → `Page` view, ring on that line, trace `Ringed p 42` |
| Edge | One ref on a short page; a ref clicked after scrolling deep → page scrolls to top first; ring target absent → trace `Line view unavailable`, never a blank switch |
| Error | `lineMap` unavailable → view still switches, trace names the missing line layer |

The trace borrows the existing stage-foot slot, so no new element is added. It
is a polite live region: it announces the result, then the slot returns to its
normal value on the next page load.

## Information architecture — text only, before CSS

Primary viewport, ranked:

1. Transcript body text — the work
2. `p 42` → `Show on page` — the one command, revealed on hover/focus
3. `SOURCE` / `NOTE` role — state

Secondary / drawer, unchanged: `§1.3` section mark, `SOURCE 24 · NOTE 0`,
`Local parse · no model call`, `Copy transcript`. No new persistent data point
enters the primary viewport. Each entry keeps its existing three data points:
ref, role, body.

## Subtraction pass — what was cut and why

- Cut 24 always-on `↗` glyphs. Twenty-four identical arrows compete with the
  text on squint; the command now appears only on hover or keyboard focus.
  Progressive disclosure, not a new widget.
- Whole 72px ref cell is the hit target, not the glyph — Fitts's Law.
- No second accent, no tint, no halo. At rest the ref is tertiary grey; accent
  appears only on hover/focus and on the ring. Greyscale hierarchy holds.
- `NOTE` refs stay plain text. A note has no spot on the printed page, so giving
  it a jump button would be a false affordance.
- No ring-on-transcript, no preview tooltip, no split view. One action, one
  destination.

## Copy

- `Show on page` — title, a two-word command
- `p 42` — a value; arrow revealed on intent
- `Ringed p 42` — what just happened
- `Line view unavailable` — names the gap, no blame

## Verification — 2026-11-28, real surface

- Gate: `pnpm verify` exit 0 — 4 typechecks, web build, `web:test` 8/8, engine 69 passed, `Grid check PASS`
- Surface: `http://127.0.0.1:5180/reader?page=42`, 1440x900, Chrome DevTools
- Rest: 24 `SOURCE` refs, arrow `opacity: 0`, label `Show on page, p 42`, title `Show on page · p 42`; the 72px cell is the button
- Hover: arrow `opacity: 1`, ref color `oklch(0.46 0.08 250)`; light `--paper oklch(0.985 0.004 250)`, dark `--paper oklch(0.20 0.012 250)`
- Click: `Page` `aria-pressed=true`, ring on line `16`, `main.view.scrollTop=0`, ring top 226px — inside the primary viewport
- Deep scroll: `scrollTop=500` before click → `0` after, ring `(Torricelli’s law4),`, trace `Ringed p 42`
- Trace placement: `.stage-foot` top 898 / bottom 918 against viewport bottom 900 — below the fold. The ring and pressed segment are the visible proof; the trace is a polite live region, not a new visible data point
- Console: zero errors, zero warnings (`includePreservedMessages: false`)
- Captures reviewed as images: `prod-light-hover.png`, `prod-light-ringed.png`, `prod-dark-hover.png`, `prod-dark-ringed.png`
- Squint: 24 arrows vanish at rest, roles stay tertiary grey, one accent on intent and one ring on result, page view stays monochrome

### Post-implementation reconciliation — 2026-11-28

- Edge row predicted `Line view unavailable` when the ring target is absent; `showOnPage` does not detect a missing target and announces `Ringed ${entry.ref}` whenever `lineMap.available`
- Error row is a guard, not a reachable UI state: `transcript` is `null` without `lineMap.available`, so no refs render and the branch cannot fire
- Both differences are recorded here, not rewritten in the pre-Vue matrix, which stays as the artifact written first

## Scope

- Production only: `ReaderView.vue` wiring and its ref styles
- No push, PR or reviewer reply — publishing stays owner-gated
- Undo is reverting the local commit named in `JOURNAL.md`
