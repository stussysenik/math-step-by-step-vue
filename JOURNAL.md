# JOURNAL.md — decisions

Append-only. A changed mind is a new entry marking the old one superseded.

## 2026-11-27 — structure gate

Owner asked for the product rewritten in Vue with TypeScript, Drizzle, Turso,
Turborepo and a Hono API. The source at `~/Desktop/math-step-by-step` is a Python
FastAPI engine behind an Expo app. SymPy, Z3, Pint, SciPy and mpmath have no Hono
equivalent; porting the engine would drop verification fidelity. Presented three
paths; owner chose to keep Python behind the Hono API.

Proposed and approved tree: `apps/engine` (Python), `apps/api` (Hono),
`apps/web` (Vue), `packages/contracts` (shared types). Root owns the manifests
and the five project docs. New top-level folders need a fresh yes.

The Python `learner.py` `events` table is the persistence contract: append-only
rows, state and annotations folded at read time. Drizzle models that table on
Turso; the Hono service reproduces the folds in TypeScript.

## 2026-11-27 — delivery gate

`pnpm install` failed `ERR_PNPM_IGNORED_BUILDS`. pnpm 12 no longer reads the
`pnpm` field in `package.json`; the `onlyBuiltDependencies` allowlist moved to
`pnpm-workspace.yaml`. Removed the dead field, added the key there, then ran
`pnpm approve-builds --all` to record approval — install exit 0.

Web typecheck failed for two reasons: the root tsconfig sets `lib: ["ES2022"]`,
so DOM globals were missing; and `App.vue` used `theme.value` in a template
where refs unwrap automatically. Added `DOM`/`DOM.Iterable` to the web tsconfig
and changed the template to `theme`.

`pnpm verify` green: 3 typechecks, web build (53 modules), 68 engine tests.
End-to-end solve through Hono returned `2, 3` with 4 verified steps. Web served
all four routes with HTTP 200. Browser-level visual verification was not run —
no browser MCP is connected in this session; HTTP and build evidence only.

Git cadence applied: local commits only. No push or PR without owner yes.

## 2026-11-27 — visual verification and devtools (supersedes the "not run" note above)

The earlier note saying browser verification was not run is superseded. Google
Chrome is installed at `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`,
so headless screenshots were captured for all four routes with
`--headless --virtual-time-budget=4000 --window-size=1440,900`, saved under the
opencode temp dir at `mss-shots/`. Solver rendered `3*x + 5 = 11` → `2` with 4
verified steps and badges; library rendered 17 problems with the topic filter;
reader and study showed honest empty states with no fake success. Fresh
`pnpm verify` exit 0 on the exact tree about to be published.

Owner asked for devtools on by default. `~/.config/opencode/opencode.json` had no
chrome-devtools MCP entry; the global mandate lists it as connected but the config
did not. Added `chrome-devtools` as a local MCP with
`["npx","-y","chrome-devtools-mcp@latest"]` and `enabled: true`, backed up the old
config to `opencode.json.bak-2026-11-27-devtools`. `opencode reload` ran;
`opencode mcp list` reports it `pending` while npx fetches, so the tools land in
a fresh session. The config repo had unrelated owner changes (a deleted rules doc
and untracked backups); only `opencode.json` was touched.

Owner authorized the push in this turn and chose a new private repo over the
existing `stussysenik/math-step-by-step`, which holds the original Python/Expo app
with unrelated history and would require a destructive force-push.

## 2026-11-27 — remote published

Created private repo `stussysenik/math-step-by-step-vue` and pushed `main` with
`git push -u origin main`. Pre-push hooks passed. Verified with
`git ls-remote origin refs/heads/main` →
`6630da023cb3aad2cca554ecba7c2bfacd68fce4`, matching local `git rev-parse main`.
No PR opened — the owner authorized the push only.

## 2026-11-27 — devtools connected (supersedes the "pending" note above)

`opencode mcp list` still reported chrome-devtools `failed: Request timed out`
after reload. The package itself starts — `npx -y chrome-devtools-mcp@latest
--help` printed its options — so the hang was the default headful Chrome launch
in this shell. Added `--headless` to the command args in
`~/.config/opencode/opencode.json`, reloaded, and `opencode mcp list` now
reports `✓ chrome-devtools connected` with 33 tools available.

## 2026-11-27 — Vue DevTools by default

Owner asked for Vue DevTools, not only the browser MCP. Context7 (`/vuejs/devtools`)
pins the version split: v9 needs Vite 8.3+, this repo is on Vite 7.3.8, so
`vite-plugin-vue-devtools@8` is the correct line (installed 8.2.1). Added it to
`apps/web/package.json` and registered `vueDevTools()` after `vue()` in
`apps/web/vite.config.ts`; no `devtools` config block applies before v9.

Verified with `pnpm verify` exit 0 (3 typechecks, web build, 68 engine tests)
and a live dev server: the served HTML carries
`/@id/virtual:vue-devtools-path:overlay.js`, and Vite prints both the
`/__devtools__/` window URL and the Option+Shift+D toggle. The plugin is
dev-server only, so the production bundle is unchanged.

## 2026-11-27 — portable design system

Owner asked for a system that enforces 4px-grid spacing and alignment and can be
reused by other codebases. Built a throwaway mock outside the repo with light
and dark proofs plus a 12-column overlay; owner approved it and the
`packages/design-system` + root `DESIGN.md` structure.

Values have one home: `tokens.css` (OKLCH palettes, 4pt scale, type scale,
radii, z-index). `index.ts` exports typed names only, no Vue dependency.
`check-grid.mjs` fails hard-coded non-zero px in spacing declarations and
checks every `--space-*` step is a multiple of 4. It is wired into
`pnpm verify` so drift cannot pass the gate.

Migration was mechanical: 302 `var(--*)` usages renamed to semantic tokens,
theme.css reduced to base/reset, 68 spacing literals converted to `--space-*`.
`--gutter` kept at 8px (`--space-2`) to preserve the existing tool density.

Proof: `pnpm verify` exit 0 — 4 typechecks, web build, 68 engine tests, grid
check PASS. Fresh Chrome screenshots of all four routes at `1440x900`
(`mss-design/prod-{solve,reader,library,study}.png` outside the repo) show warm
paper, 1px hairlines, 30/60/10 solver layout; solver still resolves
`3*x + 5 = 11` to `2` across 4 verified steps. Capture assets stay off the
repo so the diff is the fix.

No push or PR — publishing stays owner-gated.

## 2026-11-28 — reader scope approved

Owner approved the full reader feature scope against an interactive HTML mock at
`mss-reader-mock/` (light, study-answer and dark screenshots). Target is the web
app, not mobile: breakpoints, controls and gestures follow the desktop reader.

Scope: topbar with search/`/` shortcut, Read/Study/Drill modes, pager and zoom;
shelf with book card and PDF import; TOC and search from the real engine; page
stage with pin layer; Study/Tutor/Progress tabs with solver, prompt registry and
session packet; keyboard navigation; light/dark; honest loading/empty/error
states. Every count and answer comes from engine output or learner events — the
mock's fixtures are not shipped.

The demo book was forged locally from the Kreyszig 10th PDF into
`apps/engine/data/library/kreyszig-10th` (133M, 1,283 pages, 223 TOC entries).
It is local-only: `apps/engine/data/library/` is ignored, not committed, and is
never forged on app start. Hono `/books`, `/book/meta`, `/book/page/:n` and
`/book/search` were replayed against the real book with HTTP 200.

`pnpm dev` surfaces are already running (engine 8787, api 8788, web 5180) — no
relaunch. Publishing stays owner-gated; this work commits locally only.

## 2026-11-28 — reader closed

Three bugs surfaced on the live surface and were fixed at their cause:

- `/books` returns `{id, title, page_count, section_count, source}`, but the
  reader typed the shelf as `BookMeta` (which requires `toc`) and rendered
  `book.toc.length`. Added `BookListItem` to contracts and `section_count` to
  the engine shelf response; kept the approved mock's `1,283 pages · 223
  sections` line truthful instead of dropping it.
- `frame` was declared as a template ref but never bound, so `pinSpot` returned
  early and pinning was dead. Bound `ref="frame"` to `.pin-layer`, the same
  coordinate space the pin x/y use.
- `watch(activeSpot, …)` refired on every annotation reload because the
  computed returns a fresh object, calling `selectSpot` which cleared
  `answer.value`. A verified solve showed the placeholder immediately after.
  Removed the watcher: pin clicks and spot rows already call `selectSpot`
  explicitly, so it was redundant and destructive.

Console is clean: added `public/favicon.svg` for the 404 and `name` attributes
on all five reader form fields for the a11y issue. `pnpm verify` green — 4
typechecks, web build, 68 engine tests, `Grid check PASS`.

Visual proof from the real surface at 1440x900 in
`mss-reader-proof/`: `light.png`, `dark.png`, `study-answer.png` (verified
`x^2 - 4 = 0` → `-2, 2`, 4 steps). Console showed only Vite debug messages.

Demo book stays local-only and ignored. No push, PR, or reviewer reply —
publishing remains owner-gated; this change commits locally.

## 2026-11-28 — ask, locate, steps proposed

Owner asked for four reader capabilities: point at the page to ask, locate
anything and ask, a step-by-step walkthrough, and a whole-book step deck.
Proposal saved at `docs/mocks/2026-11-28-ask-locate-steps/` with `design.md`,
`mock.html`, `light.png` and `dark.png`.

Capability map: `textmap` → `locator` → `ask` → `steps` → `stepdeck`. The
mock shows the selected equation, the page-foot composer, the located answer,
the 3/4 step player with the full step list, per-section coverage meters and
the section deck with a refusal.

Two decisions recorded: the line map is forged into `lines/NNNN.json` at
import, and the deck is built lazily per section plus a manual `Build book`.
Open question: deck scope — explicit worked examples only (recommended) or
every end-of-section exercise. No production code until the owner answers.

## 2026-11-28 — ask, locate, decks: engine slices

Owner approved the proposal with "build those". Engine slices 1 and 2 landed
locally; deck scope settled on explicit `EXAMPLE n` blocks, which ships sooner
and keeps coverage honest.

- `textmap`: `bookforge.build_lines` writes `lines/NNNN.json` with normalized
  boxes; `books.forge` calls it; `GET /book/page/{n}/lines` answers
  `available: false` for older books, never a misaligned map. Demo book
  re-forged: 1,283 maps in 6.3s, page images untouched.
- `locator`: `src/locator.py` resolves `p N`, `§N.N`, `(N)`, `fig N.N` and full
  text with regex plus the existing search. Every hit carries page, section
  and the exact line when a map exists.
- `stepdeck`: `src/deck.py` scans `EXAMPLE n` blocks with a `Solution`, bounds
  candidates to lines inside that example, caches `steps.json`, and serves
  coverage, section and build routes. A first test caught example 7 borrowing
  example 6's equation from the same page; candidates are now range-bound.
  Unparseable examples are stored as refusals with reasons.
- Engine suite green at 69 passed; web slice and full gate still pending.

No push, PR or reviewer reply — publishing stays owner-gated.

## 2026-11-28 — ask, locate, steps: web slice and visual proof

Owner said "build those"; the web slice landed on top of the engine slices.

- `ReaderView.vue` carries five tabs — `Study | Steps | Deck | Tutor |
  Progress` — and one `locating` ref drives both the locate bar and the ask
  composer. `solve()` returns `SolveResponse | null` so the composer opens the
  player without depending on a narrowed ref.
- Point mode drags across line boxes to select a range. `FIND · TEXT` resolves
  references into hit rows with coverage meters; clicking a hit rings the exact
  line on the page. The deck tab loads lazily per section and a manual
  `Build book` fills the cache.
- Deep links were broken: a `bookId` watcher reset `page = 1`, so `?page=41`
  opened page 1. Removed the reset and added `openBook(id)` for shelf switches,
  which resets the page only on an actual book change.
- Missing line maps answer `available: false`; the stage foot offers a PDF
  re-import instead of showing a silently misaligned overlay.

Gate rerun after the final edit: `pnpm verify` exit 0 — 4 typechecks, web
build, 69 engine tests, `Grid check PASS`. Live replay through Hono 8788:
page-41 lines 200 with 85 boxes, locate 200 with 21 hits, deck 200 with 134
sections / 579 examples; build 200 with 579 done. Section `toc-031` shows
13 resolved cards — 1 verified, 12 honest refusals.

Visual proof from the real surface at 1440x900 in `mss-reader-proof-final/`:
`01-light-base.png`, `02-locate-hit.png`, `03-hit-ring.png`,
`04-ask-composer.png`, `05-deck-cards.png`, `06-steps-player.png`,
`07-dark.png`. Both themes read against the same book. No push, PR or
reviewer reply — publishing stays owner-gated; this change commits locally.

## 2026-11-28 — interface navigation atlas proposed

Owner asked to mock up the basic navigation of the interface: what you can see
and do everywhere. Built an interactive navigation atlas at
`docs/mocks/2026-11-28-interface-navigation/` with `mock.html`, `design.md` and
three 1440x900 shots (`light.png`, `dark.png`, `index.png`). Target is the web
app; light base with dark variant.

One JS data model (`GLOBAL` + `SURFACES`) drives the surface shells, the
Everything index and the bottom readout. Counts derive at render time: 4
surfaces, 38 zones, 58 verbs (Global 5/7, Solver 6/6, Reader 16/35, Library
4/3, Study 7/7). Clickable `data-z` zones expose role, contents, invariant and
verbs; `E` or `/` opens the index, `1–4` switch surface, `T` toggles theme,
`Esc` clears selection. Verb clicks write `mock trace · <verb>` only — never a
fake solve or reset.

Four defects found and fixed during DevTools verification: the index omitted
the 7 global verbs the header counted (added a `Global` group and chrome-zone
jump targets); five readonly fields lacked `id`/`name`; `E` typed `e` into the
focused search box (`preventDefault`); zone selection leaked across surface
switches (cleared in `render()`).

Verified in Chrome at 1440x900: console clean (zero errors, warnings, issues);
index shows 5 groups / 58 rows / header `4 surfaces · 38 zones · 58 verbs`;
clicking `Reader` in the Global group switches to `/reader` with all 16 zones;
final light, dark and index shots captured after the last edit.

No production code, no import, no token or verb added. Owner review gates any
production move. No push, PR or reviewer reply — publishing stays owner-gated.

## 2026-11-28 — calm navigation atlas proposed

Owner said the first atlas had too much clutter and asked to redesign it around
constrained-todo thinking and Scandinavian design, in the language of Apple HIG,
and to decide which text stays and which goes. Built
`docs/mocks/2026-11-28-navigation-atlas-calm/` with `mock.html`, `design.md` and
four 1440x900 shots (`light.png`, `everything.png`, `zone.png`, `dark.png`).

Same data model and same facts as the before mock: 4 surfaces, 38 zones, 58
verbs, counts derived at render time. One primary action per surface — `Solve`,
`Read`, `Find`, `Review`; every other verb behind a zone disclosure or the
`Everything` index. Visual direction: neutral OKLCH paper and ink, one muted
cool accent, system font, 1.5 line-height, 4px-grid spacing, hairlines instead
of cards. Light base with dark variant proved from the same view.

Text kept: product name, surface names, one summary line per surface, the four
primary commands, region and zone names, zone roles, `Contains` / `Invariant`,
`Everything`, `Search`, the derived count, `Light` / `Dark` showing their
value, and `Trace <verb>`. Text cut: the fake `Session 4f2a91c0` chip,
`every verb · jump to its zone`, `Go →`, the `mock trace ·` prefix, placeholder
dashes, hover tags, demo badges and the faithful shell fields.

DevTools verification at 1440x900, console clean throughout: initial Solver
view with 6 zones and one `Solve`; `e` opens 5 groups / 58 rows / header
`4 surfaces · 38 zones · 58 verbs`; search `solve` returns 3 rows;
`Solve Problem` jumps to the expanded `Problem` zone; `fastest` sets Trace;
`t` toggles dark; `2` opens Reader with 16 zones; `Escape` returns to Solver.
One copy defect fixed — `1 VERBS` now singularises. All four screenshots
captured after the final edit and reviewed as images.

Trade-off recorded: this is an information map, not a pixel-faithful shell, and
its OKLCH tokens are mock-local. No production code or token change. Owner yes
gates any production move; no push, PR or reviewer reply.

## 2026-11-28 — calm shell adopted in production

Owner approved the calm direction with "honestly yeah do this instead of what
we have currently" — read as adoption of the calm shell and surface framing,
not the mock's 58-verb `Everything` atlas. That atlas stays in
`docs/mocks/2026-11-28-navigation-atlas-calm/`: its verbs are a map, not real
app actions, and shipping them would fake capability. Engine, verified answers
and learner events untouched.

Three slices, each verified before the next:

1. Tokens and contract: `packages/design-system/src/tokens.css` moved from warm
   hue 85 to neutral hue 250, one muted cool accent, `--ink-tertiary-*` for
   quiet labels; root `DESIGN.md` records the calm direction. `check:grid` and
   web build exit 0.
2. Global shell: `apps/web/src/App.vue` rebuilt — brand and a theme button that
   shows `Light`/`Dark`, four quiet surface tabs with an accent underline. Fake
   `Session` chip removed. Grid check and web build exit 0.
3. Surface framing: solver lost its fake session footer, library lost `Open →`,
   reader lost its duplicate brand, demo badge and duplicate theme control,
   study gained one primary `Review` button. `pnpm verify` exit 0 — 4
   typechecks, web build, 69 engine tests, `Grid check PASS`.

Live-surface proof: eight 1440x900 shots from `http://127.0.0.1:5180`, four
routes in light and dark, at `docs/mocks/2026-11-28-calm-shell-production/`.
Console clean — zero errors, zero warnings. Verified as images, not just DOM.

Local commit only. No push, PR or reviewer reply — publishing stays owner-gated.

## 2026-11-28 — Reader transcript in production

Owner asked whether the parser or UI bridge was set up to read book content in
chat form, then chose Reader transcript from three readings of "chat format".
Answer: parser yes (`book.py` `page()`, `line_map()`), bridge yes (`api.ts`
`bookPage`, `bookLines`, `annotations`), chat shape no. This slice is that
third piece, deterministic end to end — no model call, no streaming, no paid
API.

Mock first, approved against screenshots at
`docs/mocks/2026-11-28-reader-transcript/`; owner yes recorded in its
`design.md`. Four verified slices followed:

1. `apps/web/src/lib/transcript.ts` — pure `buildTranscript` over `line_map()`,
   not `page.text` (flat text drops equation glyphs). Joins consecutive lines
   by id, splits at `1.4 × median(line.h)`, flags equations above
   `1.6 × median`, places notes by vertical band then `createdAt`, strips PDF
   control glyphs, never invents missing maths. `transcriptToText` backs copy.
   `apps/web/tests/transcript.test.ts` runs 8 cases on real page-42 lines.
2. `apps/web/src/views/ReaderView.vue` — `Page | Transcript` segment defaults
   to `Page`; transcript renders section mark, `p` refs, `SOURCE` / `NOTE`
   roles, headings, quotes, equation chips, counts and footer; empty, loading,
   error and unavailable states reuse Reader messages.
3. `apps/web/package.json` — web `test` script wired so `pnpm verify` runs the
   transcript tests with the rest of the gate.
4. `pnpm verify` exit 0 — 4 typechecks, web build, web:test 8/8, engine 69
   passed, `Grid check PASS`.

Live proof from `http://127.0.0.1:5180/reader` at 1440x900: page 42 transcript
renders `§1.3`, 24 `SOURCE` blocks, `SOURCE 24 · NOTE 0`, `Local parse · no
model call`. `prod-light.png` and `prod-dark.png` in the mock folder are the
same view in both themes, captured after the final edit and reviewed as images.
Console clean — only Vite debug lines. An earlier autofill issue belonged to
the `/solve` surface before navigation; reload on `/reader` reproduces zero
issues, so no out-of-scope edit was made. `Copy transcript` was clicked and the
live trace printed `Copied`.

Deviation recorded: `Copy transcript` lives in the transcript footer, not the
state column as mocked. The production state column is tabbed; a command there
would sit behind the active tab. One command, one place it can be seen.

Local commit only. No push, PR or reviewer reply — publishing stays owner-gated.

## 2026-11-28 — Show on page, transcript to printed line

Owner supplied a state-first redesign (UI State Matrix, text-only IA, grey
tokens, subtraction pass) and directed a direct-to-Vue implementation — no mock
approval round. The matrix and IA were written to `design.md` before any Vue
edit.

- `↗` is revealed on hover or focus only; the whole 72px ref cell is the button.
  Twenty-four always-on arrows lost the squint test.
- `NOTE` refs stay plain text — a note has no spot on the printed page.
- Click switches to `Page`, scrolls `main.view` to top after `nextTick`, and
  reuses `flashRing(entry.id)` so the target line is marked for 2s.
- `SourceEntry.id` is already the first line id — no new data shape or helper.
- Trace borrows the stage-foot `aria-live="polite"` slot; cleared on `loadPage`.

`pnpm verify` exit 0 — 4 typechecks, web build, web:test 8/8, engine 69,
`Grid check PASS`. Live replay at 1440x900: 24 refs, label and title confirmed,
arrow 0 at rest → 1 on hover, accent `oklch(0.46 0.08 250)`, click → `Page`
pressed + ring `16` + `scrollTop 0`, deep-scroll ref → `scrollTop 0`. Dark
`--paper oklch(0.20 0.012 250)` and light `oklch(0.985 0.004 250)` both replayed;
four shots reviewed as images. Console: zero errors, zero warnings.

Deviation recorded: `.stage-foot` sits 18px below the fold at 900px height
(bottom 918 vs 900), so the ring and pressed segment carry the visible result
and the trace serves the accessibility tree. Two pre-Vue matrix rows were
reconciled in `design.md`, not rewritten.

Local commit only. No push, PR or reviewer reply — publishing stays owner-gated.

## 2026-11-28 — mobile responsiveness

Owner asked for every breakpoint to work on mobile, including touch input. The
existing breakpoints were kept (1080/720 in solver, library and study; 1180/760
in reader). The fix is content- and input-driven, not a desktop scale-down.

- `packages/design-system/src/tokens.css` adds `--touch: 44px`; `theme.css`
  maps `--row` onto it only on coarse pointers, so dense chrome keeps its
  desktop value and grows to a real target on touch.
- `App.vue` compacts the four surface tabs at 480px and adds safe-area padding
  on all four edges; `index.html` sets `viewport-fit=cover` so the insets
  resolve. The nav tool and tabs take the 44px minimum on coarse pointers.
- `ReaderView.vue` wraps `.stage-head` at 480px so both `Page | Transcript`
  labels stay whole — `Transcript` clipped to `Transc` at 320px. `.folio` is
  nowrap, the desktop-only `⌘K` badge hides on touch, and ref buttons, segment
  and tab buttons, chips, ghost buttons and the locate input get 44px height.
  Chips and icon buttons also get a 44px minimum width so flex shrink cannot
  take them below it. The hover-only `↗` stays visible when `hover: none`.
- `SolverView.vue` gives the solve button and input the same touch minimum.
  Library and Study were audited and needed no change.

`pnpm verify` exit 0 — 4 typechecks, web build, web:test 8/8, engine 69,
`Grid check PASS`. Live replay with Chrome touch emulation at 320, 375, 414,
640, 720, 768, 1024, 1080, 1180 and 1440 on `/solve`, `/reader?page=42`,
`/library` and `/study`, in both app themes: document overflow 0 on every
combination and zero interactive targets under 44px. The only out-of-bounds
nodes at 320px are the Vue DevTools overlay, not app UI.

Real-surface screenshots at 320 and 375 in light and dark were captured in the
opencode temp dir. The app theme is reactive state on `<html data-theme>`; OS
colour scheme emulation leaves it light, so dark proof comes from the in-app
toggle. Console: zero errors, zero warnings.

Local commit only. No push, PR or reviewer reply — publishing stays owner-gated.

## 2026-11-29 — control board

- Owner asked for the ultimate modular board beside the theme tool, then: "solve
  all the state stuff … very must be working well". Every switch now changes
  DOM, handlers or persisted state; none is decorative.
- `features.ts` owns 96 typed flags, four-surface order and hidden list under
  one validated `mss.features` key. Unknown ids, non-boolean values, duplicate
  or partial orders and an all-hidden set are rejected on load. Locked ids
  (`invariants-*`) are always enabled and their switches are disabled.
- Ids are group-scoped (`solver-solve`, `reader-page-zoom`, …) because four
  labels repeat across groups; a canonical list lives in one file so the
  panel, directive and storage validation cannot drift.
- A right drawer holds the board, not a popover: 96 rows need their own scroll,
  a filter and a Theme control. Hiding the header theme tool stays reversible.
- `v-feature` hides regions reactively; behavioral flags guard the owning
  handler (`solve`, `check`, `deleteSpot`, `startDrag`, shortcuts, event
  tracking, learner/annotation loads). Chrome text and reduced-motion flags
  drive root attributes consumed by `theme.css`.
- The last visible surface cannot be hidden; hiding the active one redirects
  to the first visible surface. Reorder and visibility survive reload.
- `pnpm verify` exit 0 — 4 typechecks, web build, web:test 8/8, engine 69,
  `Grid check PASS`. The first typecheck caught a Map iteration bug in the
  directive watcher (`for…of` yielded `[el, fn]`); fixed to `.values()`.
- Live replay at 1440x900 and 390x844x2: panel 96 rows, 3 locked switches,
  `96 / 96 on`; brand off persisted across reload; Solve off hid the button;
  hiding Solver redirected `/solve` → `/reader`; grip ArrowUp reordered
  surfaces and survived reload; Restore defaults returned all 96, default
  order and full visibility. Both-theme and mobile proof:
  `docs/mocks/2026-11-29-settings/prod-{light,dark,mobile}.png`.
- Reader replay emitted a 500 on `/learner/<session>/state` from the running
  local API. No API or engine code changed in this task.
- Owner authorized push in this turn. No PR, reviewer reply or release.
