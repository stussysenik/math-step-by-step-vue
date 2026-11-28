import type { Annotation, BookLine } from "contracts";

export type TranscriptSegment = { text: string; equation: boolean; heading: boolean };

export type SourceEntry = {
  kind: "source";
  id: string;
  ref: string;
  top: number;
  bottom: number;
  segments: TranscriptSegment[];
};

export type NoteEntry = {
  kind: "note";
  id: string;
  ref: string;
  text: string;
  quote: string;
};

export type TranscriptEntry = SourceEntry | NoteEntry;

export type Transcript = {
  entries: TranscriptEntry[];
  sourceCount: number;
  noteCount: number;
};

// PDF extraction leaves control glyphs where math symbols were. A space keeps
// the gap without inventing the missing symbol.
function clean(text: string): string {
  return text
    .split("")
    .map((char) => (char.charCodeAt(0) < 32 ? " " : char))
    .join("")
    .replace(/\s+/g, " ")
    .trim();
}

// Book headings are short runs of capitals spaced for the printed page. The
// test is deterministic on extracted text — no inference about the source.
function isHeading(text: string): boolean {
  return text.length <= 48 && /^[A-Z][A-Z0-9\s.]{2,}$/.test(text);
}

// Groups consecutive lines in id order; a new block starts when consecutive
// baselines are more than 1.4 median line heights apart. Display equations are
// taller than body lines, so 1.6 median heights separates them for styling.
export function buildTranscript(
  lines: BookLine[],
  notes: Annotation[],
  page: number,
  sectionNumber: string | null,
): Transcript {
  const ordered = lines.slice().sort((a, b) => a.id.localeCompare(b.id));
  const heights = ordered.map((line) => line.h).sort((a, b) => a - b);
  const median = heights[Math.floor(heights.length / 2)] ?? 0.012;
  const splitGap = median * 1.4;
  const equationHeight = median * 1.6;
  const ref = `p ${page}`;

  const groups: BookLine[][] = [];
  let group: BookLine[] = [];
  for (const line of ordered) {
    const previous = group[group.length - 1];
    if (previous && line.y - previous.y > splitGap) {
      groups.push(group);
      group = [];
    }
    group.push(line);
  }
  if (group.length) groups.push(group);

  const sources: SourceEntry[] = [];
  for (const lines of groups) {
    const segments: TranscriptSegment[] = [];
    for (const line of lines) {
      const text = clean(line.text);
      if (text) {
        segments.push({
          text,
          equation: line.h > equationHeight,
          heading: isHeading(text),
        });
      }
    }
    if (!segments.length) continue;
    const first = lines[0]!;
    const last = lines[lines.length - 1]!;
    sources.push({
      kind: "source",
      id: first.id,
      ref,
      top: first.y,
      bottom: last.y + last.h,
      segments,
    });
  }

  const placed = notes
    .filter((note) => note.page === page && (note.note || note.problem))
    .sort((a, b) => a.y - b.y || a.createdAt - b.createdAt);
  const entries: TranscriptEntry[] = [];
  let cursor = 0;
  for (const note of placed) {
    while (cursor < sources.length && sources[cursor]!.bottom <= note.y) {
      entries.push(sources[cursor]!);
      cursor += 1;
    }
    entries.push({
      kind: "note",
      id: note.id,
      ref,
      text: note.note || note.problem,
      quote: [
        sectionNumber ? `§${sectionNumber}` : "",
        `y ${note.y.toFixed(2)}`,
      ]
        .filter(Boolean)
        .join(" · "),
    });
  }
  entries.push(...sources.slice(cursor));

  return {
    entries,
    sourceCount: sources.length,
    noteCount: placed.length,
  };
}

// Plain-text form for the clipboard. One entry per line, same roles and refs
// the reader sees, so the copied text matches the visible transcript.
export function transcriptToText(transcript: Transcript): string {
  return transcript.entries
    .map((entry) => {
      const role = entry.kind === "note" ? "NOTE" : "SOURCE";
      const body =
        entry.kind === "note"
          ? [entry.text, entry.quote].filter(Boolean).join(" · ")
          : entry.segments.map((segment) => segment.text).join(" ");
      return `[${entry.ref} ${role}] ${body}`;
    })
    .join("\n");
}
