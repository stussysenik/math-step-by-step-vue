# math-step-by-step-vue

Verified step-by-step math solving for undergraduate and graduate homework.
One full answer per request, in `clearest` or `fastest` mode, with a proof badge
and an exact step count.

Read first: `AGENTS.md` (project deltas), `DOCS.md` (board), `JOURNAL.md` (why),
and `~/Desktop/math-step-by-step/docs/BRIEF.md` (the owner's original words).

## Layout

```
apps/engine     Python FastAPI verification core — SymPy, Pydantic, FastAPI
apps/api        Hono API — Drizzle/Turso events, learner folds, engine proxy
apps/web        Vue 3 + TypeScript + Vite — solver, reader, practice, study state
packages/contracts      shared TypeScript contracts
packages/design-system  portable tokens (CSS + typed names), no framework
```

Design contract: `DESIGN.md`. Web spacing uses `--space-*` on the 4px grid.

## Commands

| Command | Effect |
| --- | --- |
| `pnpm dev` | Start engine, Hono API and Vue web together |
| `pnpm dev:web` | Start Vue web on a pinned port |
| `pnpm dev:api` | Start Hono API only |
| `pnpm dev:engine` | Start Python engine only |
| `pnpm db:generate` | Generate a Drizzle migration from the schema |
| `pnpm db:push` | Push the schema to the configured Turso/local database |
| `pnpm test` | Python suite |
| `pnpm typecheck` | TypeScript across all packages |
| `pnpm check:grid` | Fail hard-coded px in web spacing declarations |
| `pnpm verify` | Typecheck, build, test and grid check before a verdict |

Engine listens on 8787, Hono on 8788, Vue on 5180. `dev` owns the whole process
tree; Ctrl+C releases every port. Commands are a contract; this table changes
with them.

## Configuration

| Variable | Default | Owner |
| --- | --- | --- |
| `ENGINE_URL` | `http://127.0.0.1:8787` | Hono → Python |
| `TURSO_DATABASE_URL` | `file:./data/learner.db` | Drizzle client |
| `TURSO_AUTH_TOKEN` | unset | Turso remote only |

The local `file:` default keeps development free. A Turso remote is opt-in and
needs `TURSO_DATABASE_URL` plus `TURSO_AUTH_TOKEN`.

## Universal intake

`POST /claim` takes `{domain, payload, mode}` and routes any extracted claim to
its checker. Algebra and calculus adapters ship today; new domains plug into the
engine without rewriting the pipeline. Copyrighted textbook pages are solve
inputs only — never corpus material.
