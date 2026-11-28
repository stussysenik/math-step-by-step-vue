# DOCS.md — developer board

Role: mutable board. `## Active` is rewritten in place; `## Tasks` is append-only
and dated. A tick is a claim — only tick what a verified command printed.

## Active

- Stack: Vue 3 + TS, Hono + TS, Drizzle + Turso, Turborepo, Python FastAPI engine
- Ports: engine 8787, Hono 8788, web 5180
- Structure gate approved 2026-11-27; see `AGENTS.md`
- All five slices verified — `pnpm verify` green: 3 typechecks, web build, 68 engine tests
- Solve end-to-end via Hono: `x^2 - 5*x + 6 = 0` → `2, 3`, 4 verified steps
- Web serves all four routes on `127.0.0.1:5180` (HTTP 200 each)
- Visual check done: headless Chrome screenshots of all four routes; solver shows `3*x + 5 = 11` → `2`, 4 verified steps
- Owner chose a new private repo for the push; original `math-step-by-step` stays untouched
- Pushed `main` to `stussysenik/math-step-by-step-vue` (private); remote tip `a54186a` matches local
- Vue DevTools on by default in dev — `vite-plugin-vue-devtools@8.2.1`, toggled with Option+Shift+D
- Portable design system live — `packages/design-system` plus root `DESIGN.md`; web migrated onto tokens
- `pnpm verify` green after migration — 4 typechecks, web build, 68 engine tests, grid check
- Fresh Chrome screenshots of all four routes captured post-migration; solver shows `3*x + 5 = 11` → `2`, 4 verified steps
- Ask, locate and steps live in the reader: point selection, locate hits with rings, step player, lazy decks, coverage meters
- `pnpm verify` green after the final deep-link fix — 4 typechecks, web build, 69 engine tests, grid check
- Seven 1440x900 screenshots from the live surface, light and dark, in `mss-reader-proof-final/`
- Navigation atlas kept as before: `docs/mocks/2026-11-28-interface-navigation/`, 4 surfaces · 38 zones · 58 verbs, console clean
- Calm atlas approved 2026-11-28: `docs/mocks/2026-11-28-navigation-atlas-calm/`, one action per surface, 4 shots, text keep/cut in `design.md`
- Calm shell live in production: neutral hue 250, quiet tabs, one primary action per surface; the 58-verb `Everything` atlas stays mock-only
- `pnpm verify` green after calm adoption — 4 typechecks, web build, 69 engine tests, grid check
- Live proof: eight 1440x900 shots, four routes in light and dark, `docs/mocks/2026-11-28-calm-shell-production/`; console clean
- Reader transcript live: `Page | Transcript` segment, 24 `SOURCE` blocks from page 42, section mark, counts, `Copy transcript`; no model call
- `pnpm verify` green after transcript — 4 typechecks, web build, web:test 8/8, engine 69 passed, grid check PASS
- Live proof: `prod-light.png` and `prod-dark.png` in `docs/mocks/2026-11-28-reader-transcript/`; same view, console clean, `Copied` trace
- Show on page live: 24 `SOURCE` refs jump to the printed line; hover-only `↗`, ring, scroll reset, polite trace — `pnpm verify` green (4 typechecks, build, web 8/8, engine 69, grid PASS)
- Live proof: four 1440x900 shots, both themes, in `docs/mocks/2026-11-28-transcript-show-on-page/`; console clean
- Mobile responsive: 44px coarse-pointer targets, 480px shell/reader compaction, safe-area insets; zero overflow and zero sub-44px targets at 320–1440 in both themes

### Control board — in progress 2026-11-29

Owner directive: every app feature toggleable from one control board beside the theme tool, with real persisted state — no "feels off" toggles.
Plan, in order; each slice verified before the next:

1. Mock + light/dark/mobile proof — `docs/mocks/2026-11-29-settings/`, 96 modules, 3 locked invariants
2. `features.ts` — typed flags, validation, localStorage, surface order/visibility, DOM directive
3. `SettingsPanel.vue` + `App.vue` — filter, grouped switches, nav reorder, close/focus contract
4. Wire flags into Solver, Reader, Library, Study and the three components
5. `pnpm verify`, live light/dark screenshots, journal entry, local commit only

### Reader transcript — proposed 2026-11-28

Owner asked whether the parser or UI bridge was set up to read book content in
chat form. Answer: parser and bridge exist, chat shape does not. Owner chose
**Reader transcript** from three meanings of "chat format".

- Source of truth: `book.py` `line_map()` (not `page.text`). The line map keeps
  equation tokens such as `v(t)  0.60022gh(t)` that the flat page text drops.
- Shape: a page-scoped stream of `SOURCE` blocks plus `NOTE` messages, each
  carrying a `p <n>` ref and the section ref. No persona, no avatar, no bubble —
  neutral roles on hairlines, per `DESIGN.md`.
- Grouping: consecutive lines joined in id order; split where the vertical gap
  exceeds 1.4x the page's median line height. Control characters from PDF
  extraction are stripped; missing glyphs are never reconstructed.
- Notes: `api.annotations()` for the current book; a note is placed after the
  last source block whose vertical band sits above the note's `y`, ties by
  `createdAt`. Deterministic, no model call, no streaming, no paid API.
- Surface: one `Page | Transcript` segment in the reader stage head; `Copy
  transcript` is the single explicit command. Empty, loading and error states
  are honest.
- Gate: mock first at `docs/mocks/2026-11-28-reader-transcript/`. Production
  code moves only after owner yes against the screenshots.

Plan, in order; each slice verified before the next:

1. Board, journal, mock, light + dark screenshots (this slice)
2. Pure `buildTranscript` module + unit test against real page-42 line data
3. `ReaderView.vue` segment and transcript render, wired to `bookPage`, `bookLines`, `annotations`
4. `pnpm verify`, live light + dark screenshot replay, console clean
5. Local commit only — push, PR and reviewer replies stay owner-gated

### Approved reader build — owner yes 2026-11-28

Interactive mock approved (`mss-reader-mock/mock.html`, screenshots `light.png`,
`study-answer.png`, `dark.png`). Demo book forged locally as `kreyszig-10th`:
133M, 1,283 pages, 223 TOC entries; stays out of git.

Plan, in order; each slice verified before the next:

1. Board, journal, `.gitignore` for the local book (this slice)
2. Contracts + web API: `Prompt` type, `api.prompts()`, real reader data only
3. `ReaderView.vue`: topbar, pager, zoom, shortcuts, shelf, TOC, search, page stage, pin layer
4. `ReaderView.vue`: Study / Tutor / Progress tabs, solver, prompts, session packet, honest states
5. `pnpm verify`, live book-route replay, 1440x900 light + dark screenshots from the real surface
6. Local commit only — push/PR stay owner-gated

Reader complete 2026-11-28. All six slices verified: `pnpm verify` green
(4 typechecks, web build, 68 engine tests, grid check), book routes replayed
HTTP 200, three 1440x900 screenshots captured from the live surface. Console
clean — favicon added, all reader form fields named.

Out: streaming, paid APIs, forging the book on app start. Counts and answers in
the mock were fixtures; production reads engine output and learner events.

## Tasks

- 2026-11-27 — done — Slice 0: root scaffolding, contracts, project docs — `pnpm --filter contracts typecheck` exit 0
- 2026-11-27 — done — Slice 1: copy Python engine, prove `/solve` responds — 68 pytest passed
- 2026-11-27 — done — Slice 2: Hono API, Drizzle/Turso schema, learner folds — `/solve`, `/events`, `/learner/*/state` matched engine
- 2026-11-27 — done — Slice 3: Vue web surface against the Hono contract — `vue-tsc --noEmit` + `vite build` exit 0
- 2026-11-27 — done — Slice 4: full verify, smoke test, README sync — `pnpm verify` green; web routes 200
- 2026-11-27 — done — Slice 5: visual verification — headless Chrome, four routes, real and empty states
- 2026-11-27 — done — Slice 6: create private remote and push `main` — `git ls-remote` matched local tip
- 2026-11-27 — done — Slice 7: Vue DevTools by default in dev — `pnpm verify` exit 0; `/@id/virtual:vue-devtools-path:overlay.js` served
- 2026-11-27 — done — Slice 8: design-system package, root `DESIGN.md` — owner approved mock; `check:grid` wired into `verify`
- 2026-11-27 — done — Slice 9: web token migration — 302 `var(--*)` usages renamed, 68 spacing literals tokenized; `pnpm verify` exit 0
- 2026-11-27 — done — Slice 10: post-migration visual verification — four Chrome screenshots; warm paper, 30/60/10 layout intact
- 2026-11-28 — done — Reader 1: board, journal, `.gitignore` for the local book — `git check-ignore` matched
- 2026-11-28 — done — Reader 2: contracts + web API for real reader data — `vue-tsc --noEmit` exit 0
- 2026-11-28 — done — Reader 3: topbar, pager, zoom, shelf, TOC, search, pin layer — live Chrome snapshot
- 2026-11-28 — done — Reader 4: Study/Tutor/Progress, solver, prompts, session packet — live solve `x^2 - 4 = 0` → `-2, 2`, 4 verified steps
- 2026-11-28 — done — Reader 5: gate + book-route replay + light/dark/study-answer screenshots — `pnpm verify` exit 0, routes 200, 1440x900 proof
- 2026-11-28 — done — Reader 6: console cleanup + local commit — favicon, named fields; console has only Vite debug
- 2026-11-28 — done — Ask 1: textmap line forge + lines route — `uv run pytest -q` 69 passed
- 2026-11-28 — done — Ask 2: locator + lazy step deck engine routes — `uv run pytest -q` 69 passed
- 2026-11-28 — done — Ask 3: web reader point, locate, steps, decks — `pnpm verify` exit 0, Hono replay 200
- 2026-11-28 — done — Ask 4: deep-link page fix + visual proof — `?page=41` opens p41, seven screenshots light and dark
- 2026-11-28 — proposed — Interface navigation atlas: 4 surfaces · 38 zones · 58 verbs — DevTools 1440x900, console clean, owner review pending
- 2026-11-28 — proposed — Calm atlas redesign: constrained todo, Scandinavian, HIG — 4 shots, console clean, text keep/cut in `design.md`, owner review pending (superseded below)
- 2026-11-28 — done — Owner yes: calm direction adopted for production; 58-verb atlas stays mock-only — supersedes the two atlas "owner review pending" rows
- 2026-11-28 — done — Calm tokens: neutral hue 250, `--ink-tertiary-*`, `DESIGN.md` reconciled — `check:grid` + web build exit 0
- 2026-11-28 — done — Calm shell: quiet tabs, theme shows `Light`/`Dark`, fake session chip removed — grid + build exit 0
- 2026-11-28 — done — Calm framing: solver, library, reader, study; one primary action per surface — `pnpm verify` exit 0, 69 tests
- 2026-11-28 — done — Live proof: eight 1440x900 shots, 4 routes × light/dark, console clean — `docs/mocks/2026-11-28-calm-shell-production/`
- 2026-11-28 — done — Reader transcript 1: spec, mock + light/dark shots — Chrome DevTools 1440x900, owner yes against `design.md`
- 2026-11-28 — done — Reader transcript 2: pure `buildTranscript` + 8 tests — `web:test` 8/8 against real page-42 lines
- 2026-11-28 — done — Reader transcript 3: segment, render, notes, equations, copy, honest states — `vue-tsc --noEmit` exit 0
- 2026-11-28 — done — Reader transcript 4: gate + live proof — `pnpm verify` exit 0, `SOURCE 24 · NOTE 0`, `Copied`, console clean
- 2026-11-28 — done — Reader transcript 5: local commits `6bc5806`, `c30f605` — no push, PR or reviewer reply
- 2026-11-28 — done — Show on page: hover/focus refs, ring, scroll reset, trace — `pnpm verify` exit 0, both-theme replay, console clean
- 2026-11-28 — done — Mobile 1: `--touch` token + coarse-pointer targets in shell, theme, solver, reader — `pnpm verify` exit 0
- 2026-11-28 — done — Mobile 2: 480px shell/reader compaction, folio nowrap, safe-area insets — live replay 320–1440, both themes
- 2026-11-28 — done — Mobile 3: visual proof + console — 320/375 shots light and dark, zero errors/warnings, local commit only
- 2026-11-29 — done — Control board mock: 96 modules, 3 locked invariants, filter, surface reorder — light/dark/mobile shots, console clean
- 2026-11-29 — done — Control board: real state, panel, wiring — `pnpm verify` exit 0, live reload/reorder/hide/restore replay, both-theme + mobile proof
