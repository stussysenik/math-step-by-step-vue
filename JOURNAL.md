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
