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
- Pushed `main` to `stussysenik/math-step-by-step-vue` (private); remote tip `6630da0` matches local

## Tasks

- 2026-11-27 — done — Slice 0: root scaffolding, contracts, project docs — `pnpm --filter contracts typecheck` exit 0
- 2026-11-27 — done — Slice 1: copy Python engine, prove `/solve` responds — 68 pytest passed
- 2026-11-27 — done — Slice 2: Hono API, Drizzle/Turso schema, learner folds — `/solve`, `/events`, `/learner/*/state` matched engine
- 2026-11-27 — done — Slice 3: Vue web surface against the Hono contract — `vue-tsc --noEmit` + `vite build` exit 0
- 2026-11-27 — done — Slice 4: full verify, smoke test, README sync — `pnpm verify` green; web routes 200
- 2026-11-27 — done — Slice 5: visual verification — headless Chrome, four routes, real and empty states
- 2026-11-27 — opened — Slice 6: create private remote and push `main`; verify with `git ls-remote`
