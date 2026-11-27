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
