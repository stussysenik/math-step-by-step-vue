# DESIGN.md — design contract

Role: this file is the design authority for the repo. It outranks any local
theme file. Tokens have one home in `packages/design-system/src/tokens.css`;
this document records the decisions behind them.

Approved 2026-11-27 from the throwaway mock at `docs/mocks`-style location
(proof kept outside the repo). Light is the base; dark is a variant proved
against it.

## Grid and spacing

- Base unit `4px`; scale `4 / 8 / 12 / 16 / 24 / 32 / 48 / 64 / 96` as
  `--space-1 … --space-9`. Every step is a multiple of the unit — enforced by
  `pnpm --filter design-system check:grid`.
- 12-column layout grid, 16px gap, 1440px max content width.
- Chrome sits on the grid: 24px rows, 8px gutters, 1px hairlines, 2–6px radii.
- `check-grid` fails any hard-coded non-zero px in `padding`, `margin`, `gap`,
  `row-gap`, `column-gap` or `inset` under `apps/web/src`.

## Layout

- Three regions: rail / work / state. Solver reads 30 / 60 / 10.
- Proportion before enumeration: the work takes the space; controls and state
  take what they need.

## Type

- Sizes `11 / 12 / 14 / 20 / 28` (`micro / chrome / body / lead / display`).
- Leading `16 / 16 / 20 / 28 / 36` lands on the 4px baseline.
- Monochrome carries the surface; one accent marks interaction; colour marks
  state only (`verified`, `refused`).

## Theme

- OKLCH palettes declared once as `--*-light` / `--*-dark`, switched by aliases
  (`--paper`, `--ink`, `--accent`, …).
- `:root` is light. `[data-theme="dark"]` forces dark; absent an explicit
  theme, `prefers-color-scheme: dark` applies.

## Portability

- The package is framework-free: CSS custom properties plus typed names in
  `src/index.ts`. No Vue, no build step. Other codebases import
  `design-system/tokens.css` and use the same names.
