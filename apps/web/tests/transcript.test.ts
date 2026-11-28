import assert from "node:assert/strict";
import test from "node:test";
import type { Annotation, BookLine } from "contracts";
import {
  buildTranscript,
  transcriptToText,
  type SourceEntry,
} from "../src/lib/transcript.ts";

// Verbatim from GET /book/page/42/lines?book=kreyszig-10th (first 26 of 93).
// Control glyphs are kept here on purpose — the builder must strip them.
const LINES: BookLine[] = [
  { id: "L0042-000", text: "16", y: 0.050468, h: 0.013183, x: 0, w: 0 },
  { id: "L0042-001", text: "CHAP. 1", y: 0.05051, h: 0.013183, x: 0, w: 0 },
  { id: "L0042-002", text: "First-Order ODEs", y: 0.05051, h: 0.013183, x: 0, w: 0 },
  { id: "L0042-003", text: "t \x03 8", y: 0.087938, h: 0.011511, x: 0, w: 0 },
  { id: "L0042-004", text: "Step 5. Answer and interpretation. 6 A.M. is", y: 0.088235, h: 0.011214, x: 0, w: 0 },
  { id: "L0042-005", text: "(namely, 8 hours after 10 P.M.), and", y: 0.088348, h: 0.011102, x: 0, w: 0 },
  { id: "L0042-006", text: "Tp(8) \x03 45 \x04 25e\x020.056 \x03 8 \x03 613°F4.", y: 0.10579, h: 0.026633, x: 0, w: 0 },
  { id: "L0042-007", text: "\x02", y: 0.138451, h: 0.013877, x: 0, w: 0 },
  { id: "L0042-008", text: "Hence the temperature in the building dropped 9°F, a result that looks reasonable.", y: 0.141081, h: 0.011102, x: 0, w: 0 },
  { id: "L0042-009", text: "E X A M P L E 7", y: 0.186754, h: 0.013183, x: 0, w: 0 },
  { id: "L0042-010", text: "Leaking Tank. Outflow of Water Through a Hole (Torricelli’s Law)", y: 0.186754, h: 0.013183, x: 0, w: 0 },
  { id: "L0042-011", text: "This is another prototype engineering problem that leads to an ODE. It concerns the outflow of water from a", y: 0.210467, h: 0.011102, x: 0, w: 0 },
  { id: "L0042-012", text: "cylindrical tank with a hole at the bottom (Fig. 13). You are asked to find the height of the water in the tank at", y: 0.224344, h: 0.011102, x: 0, w: 0 },
  { id: "L0042-013", text: "v(t) \x03 0.60022gh(t)", y: 0.237567, h: 0.065877, x: 0, w: 0 },
  { id: "L0042-014", text: "any time if the tank has diameter 2 m, the hole has diameter 1 cm, and the initial height of the water when the", y: 0.238221, h: 0.011102, x: 0, w: 0 },
  { id: "L0042-015", text: "hole is opened is 2.25 m. When will the tank be empty?", y: 0.252098, h: 0.011102, x: 0, w: 0 },
  { id: "L0042-016", text: "Physical information. Under the influence of gravity the outflowing water has velocity", y: 0.265863, h: 0.011214, x: 0, w: 0 },
  { id: "L0042-017", text: "(Torricelli’s law4),", y: 0.29081, h: 0.012521, x: 0, w: 0 },
  { id: "L0042-018", text: "(7)", y: 0.292342, h: 0.011102, x: 0, w: 0 },
  { id: "L0042-019", text: "g \x03 980 cm>sec2 \x03 32.17 ft>sec2", y: 0.309784, h: 0.026633, x: 0, w: 0 },
  { id: "L0042-020", text: "h(t)", y: 0.318596, h: 0.011214, x: 0, w: 0 },
  { id: "L0042-021", text: "is the height of the water above the hole at time t, and", y: 0.318596, h: 0.011214, x: 0, w: 0 },
  { id: "L0042-022", text: "where", y: 0.318709, h: 0.011102, x: 0, w: 0 },
  { id: "L0042-023", text: "is the", y: 0.318709, h: 0.011102, x: 0, w: 0 },
  { id: "L0042-024", text: "acceleration of gravity at the surface of the earth.", y: 0.332586, h: 0.011102, x: 0, w: 0 },
  { id: "L0042-025", text: "Solution.", y: 0.351143, h: 0.013877, x: 0, w: 0 },
];

function note(overrides: Partial<Annotation>): Annotation {
  return {
    id: "note-1",
    page: 42,
    x: 0.5,
    y: 0.35,
    note: "Check the minus sign",
    problem: "",
    kind: "equation",
    book: "kreyszig-10th",
    section: "1.3 Separable ODEs. Modeling",
    result: null,
    createdAt: 1,
    ...overrides,
  };
}

test("groups consecutive lines at baseline gaps over 1.4 median heights", () => {
  const result = buildTranscript(LINES, [], 42, "1.3");
  assert.equal(result.sourceCount, 9);
  assert.equal((result.entries[0] as SourceEntry).id, "L0042-000");
  assert.equal((result.entries[1] as SourceEntry).id, "L0042-003");
  assert.equal((result.entries[4] as SourceEntry).id, "L0042-009");
  assert.equal((result.entries[8] as SourceEntry).id, "L0042-025");
});

function segment(result: ReturnType<typeof buildTranscript>, text: string) {
  for (const entry of result.entries) {
    if (entry.kind !== "source") continue;
    const found = entry.segments.find((item) => item.text === text);
    if (found) return found;
  }
  return undefined;
}

test("strips PDF control glyphs without inventing symbols", () => {
  const result = buildTranscript(LINES, [], 42, "1.3");
  const second = result.entries[1] as SourceEntry;
  assert.equal(second.segments[0]?.text, "t 8");
  assert.equal(segment(result, "v(t) 0.60022gh(t)")?.text, "v(t) 0.60022gh(t)");
});

test("drops lines that are empty after control characters are stripped", () => {
  const result = buildTranscript(LINES, [], 42, "1.3");
  const all = result.entries.flatMap((entry) =>
    entry.kind === "source" ? entry.segments.map((segment) => segment.text) : [],
  );
  assert.equal(all.includes(""), false);
  const afterStray = result.entries[3] as SourceEntry;
  assert.equal(afterStray.segments[0]?.text.startsWith("Hence the temperature"), true);
});

test("marks only tall display lines as equations", () => {
  const result = buildTranscript(LINES, [], 42, "1.3");
  assert.equal(segment(result, "v(t) 0.60022gh(t)")?.equation, true);
  assert.equal(
    segment(result, "g 980 cm>sec2 32.17 ft>sec2")?.equation,
    true,
  );
  assert.equal(
    segment(result, "This is another prototype engineering problem that leads to an ODE. It concerns the outflow of water from a")
      ?.equation,
    false,
  );
});

test("places notes after the last source block above their y, ties by createdAt", () => {
  const first = note({ id: "early", y: 0.35, note: "Check the minus sign", createdAt: 1 });
  const second = note({ id: "late", y: 0.35, note: "Same band", createdAt: 2 });
  const result = buildTranscript(LINES, [second, first], 42, "1.3");
  assert.equal(result.noteCount, 2);
  assert.deepEqual(
    result.entries.slice(8, 10).map((entry) => entry.id),
    ["early", "late"],
  );
  assert.equal(result.entries[9]?.kind, "note");
  assert.equal(result.entries[10]?.id, "L0042-025");
});

test("ignores notes on other pages and empty notes", () => {
  const result = buildTranscript(
    LINES,
    [
      note({ id: "other", page: 41 }),
      note({ id: "blank", note: "", problem: "" }),
    ],
    42,
    "1.3",
  );
  assert.equal(result.noteCount, 0);
  assert.equal(result.entries.length, result.sourceCount);
});

test("marks spaced capitals as headings, not body lines", () => {
  const result = buildTranscript(LINES, [], 42, "1.3");
  assert.equal(segment(result, "E X A M P L E 7")?.heading, true);
  assert.equal(
    segment(result, "Leaking Tank. Outflow of Water Through a Hole (Torricelli’s Law)")
      ?.heading,
    false,
  );
});

test("copy text carries the same refs and roles as the view", () => {
  const result = buildTranscript(LINES, [note({ id: "n", y: 0.35 })], 42, "1.3");
  const text = transcriptToText(result);
  const lines = text.split("\n");
  assert.equal(lines.length, result.entries.length);
  assert.equal(lines[0]?.startsWith("[p 42 SOURCE] 16"), true);
  assert.equal(
    lines.some((line) =>
      line.startsWith("[p 42 NOTE] Check the minus sign · §1.3 · y 0.35"),
    ),
    true,
  );
});
