# AGENTS.md — project deltas

Global rule file: `~/Desktop/ULTIMATE.md/ULTIMATE.md`. This file holds project
deltas only and outranks the global mandate.

## Origin
- OpenCode session started 2026-11-27 in `~/Desktop/math-step-by-step-vue-js`
- Source of the product: `~/Desktop/math-step-by-step` (read-only reference)
- Owner decision 2026-11-27: keep the Python engine, put Hono in front
- Owner decision 2026-11-27: structure gate approved — tree below is fixed

## Deltas
- Backend stays Python FastAPI for the math core: SymPy, Z3, Pint, SciPy, mpmath
  cannot run under Hono; `apps/engine` is a verbatim copy of the source engine
- `apps/api` is Hono + TypeScript; it owns Drizzle/Turso persistence and proxies
  `/solve`, `/compute`, `/claim`, `/check`, `/problems`, `/sources`, `/prompts`,
  `/books`, `/book*` to the Python engine over HTTP
- `apps/web` is Vue 3 + TypeScript + Vite; Expo Router is gone
- The Python `learner.py` append-only `events` table is the contract; the Hono
  folds reproduce `state`, `annotations` and `context` exactly
- Answers are complete in one response — no streaming partial prose
- Two modes: `clearest` and `fastest`; every answer carries `step_count`
- Refusal is a full answer with a reason — never a blank or unverified step
- Verification is local and free; no paid API, no Wolfram production license
- No remote push or PR without explicit owner authorization in that turn
- `apps/engine` has a minimal `package.json` only so Turbo can orchestrate it;
  it carries no JS dependencies
- `packages/design-system` is framework-free: CSS custom properties in
  `tokens.css` plus typed names in `index.ts`; no Vue dependency, consumable by
  other codebases. Root `DESIGN.md` is the design contract and outranks local
  theme files
- Web spacing must use `--space-*` tokens on the 4px grid; `check-grid` is part
  of `pnpm verify` and fails hard-coded non-zero px in spacing declarations

## Device facts
- Node 22.23.5, pnpm 12.18.0, Python 3.13.12, uv 0.10.4
- Local root: `~/Desktop/math-step-by-step-vue-js`

## Structure gate
Agreed layout 2026-11-27: root owns `package.json`, `pnpm-workspace.yaml`,
`turbo.json`, `tsconfig.json`, `README.md`, `AGENTS.md`, `DOCS.md`, `JOURNAL.md`;
`apps/` holds `engine`, `api`, `web`; `packages/contracts` holds shared types.
New top-level folders need a fresh owner yes.
