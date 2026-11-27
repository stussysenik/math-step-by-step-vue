/** Token names only — values have one home in tokens.css. */
export const spaceSteps = [1, 2, 3, 4, 5, 6, 7, 8, 9] as const;
export type SpaceStep = (typeof spaceSteps)[number];

export function space(step: SpaceStep): string {
  return `var(--space-${step})` as const;
}

export const textStyles = ["micro", "chrome", "body", "lead", "display"] as const;
export type TextStyle = (typeof textStyles)[number];

export function text(style: TextStyle): string {
  return `var(--text-${style})` as const;
}

export const themes = ["light", "dark"] as const;
export type Theme = (typeof themes)[number];

export const grid = {
  unit: "var(--grid-unit)",
  columns: "var(--grid-columns)",
  gap: "var(--grid-gap)",
  max: "var(--layout-max)",
} as const;
