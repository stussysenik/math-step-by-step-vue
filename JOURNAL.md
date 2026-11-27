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
