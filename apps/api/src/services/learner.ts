import { asc, eq } from "drizzle-orm";
import type {
  Annotation,
  EventBatch,
  EventReceipt,
  LearnerContext,
  LearnerState,
  WeakPage,
} from "contracts";
import { db } from "../db/client.ts";
import { events } from "../db/schema.ts";

type Row = typeof events.$inferSelect;
type Payload = Record<string, unknown>;
type Weak = [score: number, page: number, section: string | null, reason: string];

const VERBS = new Set([
  "page_view", "toc_jump", "search", "mode", "spot_create", "spot_delete",
  "note_edit", "solve", "reveal", "check", "copy_prompt", "copy_notes",
]);
const DWELL_CAP = 600;

const text = (value: unknown, fallback = ""): string =>
  typeof value === "string" ? value : fallback;
const number = (value: unknown, fallback = 0): number =>
  typeof value === "number" ? value : fallback;
const nullableText = (value: unknown): string | null =>
  typeof value === "string" ? value : null;
const now = (): string => new Date().toISOString().replace(/\.\d{3}Z$/, "Z");

function payloadOf(row: Row): Payload {
  try {
    const value: unknown = JSON.parse(row.payload || "{}");
    return value && typeof value === "object" && !Array.isArray(value)
      ? (value as Payload)
      : {};
  } catch {
    return {};
  }
}

function seconds(value: string): number {
  const parsed = Date.parse(value);
  return Number.isNaN(parsed) ? 0 : parsed / 1000;
}

async function rows(session: string): Promise<Row[]> {
  return db
    .select()
    .from(events)
    .where(eq(events.session, session))
    .orderBy(asc(events.id));
}

export async function record(batch: EventBatch): Promise<EventReceipt> {
  const session = (batch.session ?? "").trim();
  if (!session) {
    return { accepted: 0, dropped: batch.events.length, reason: "missing session" };
  }
  const values: (typeof events.$inferInsert)[] = [];
  let dropped = 0;
  for (const event of batch.events) {
    const verb = String(event.verb ?? "");
    if (!VERBS.has(verb)) {
      dropped += 1;
      continue;
    }
    values.push({
      ts: event.ts || now(),
      session,
      subject: (batch.subject || "book").slice(0, 40),
      verb,
      page: Number.isInteger(event.page) ? event.page! : null,
      section: event.section ? event.section.slice(0, 120) : null,
      object: event.object ? event.object.slice(0, 200) : null,
      payload: JSON.stringify(event.payload ?? {}),
    });
  }
  if (values.length) await db.insert(events).values(values);
  return { accepted: values.length, dropped };
}

function foldSpots(rows: Row[]): Map<string, Annotation> {
  const spots = new Map<string, Annotation>();
  for (const row of rows) {
    const payload = payloadOf(row);
    const sid = text(
      row.verb === "solve" ? payload.spot : row.object ?? payload.id,
    );
    if (row.verb === "spot_create") {
      if (!sid) continue;
      spots.set(sid, {
        id: sid,
        page: row.page,
        x: number(payload.x, 0.5),
        y: number(payload.y, 0.5),
        note: "",
        problem: "",
        kind: text(payload.kind, "equation"),
        book: nullableText(payload.book),
        section: row.section,
        result: null,
        createdAt: number(payload.createdAt),
      });
      continue;
    }
    const spot = spots.get(sid);
    if (!spot) continue;
    if (row.verb === "spot_delete") {
      spots.delete(sid);
    } else if (row.verb === "note_edit") {
      spot.note = text(payload.note);
      if ("problem" in payload) spot.problem = text(payload.problem);
    } else if (row.verb === "solve" && sid) {
      spot.problem = text(payload.problem, spot.problem);
      if (typeof payload.kind === "string") spot.kind = payload.kind;
      spot.result = {
        badge: nullableText(payload.badge),
        step_count: number(payload.step_count),
        answer: nullableText(payload.answer),
        reason: nullableText(payload.reason),
      };
    }
  }
  return spots;
}

export async function annotations(
  session: string,
  book: string | null = null,
): Promise<Annotation[]> {
  const items = [...foldSpots(await rows(session)).values()].filter(
    (spot) => book === null || spot.book === null || spot.book === book,
  );
  return items.sort(
    (a, b) => (a.page ?? 0) - (b.page ?? 0) || a.createdAt - b.createdAt,
  );
}

export async function state(session: string): Promise<LearnerState> {
  const history = await rows(session);
  const pages = new Map<
    number,
    { views: number; seconds: number; section: string | null }
  >();
  const solves = { verified: 0, refused: 0 };
  const reveals = new Map<number, number>();
  const checks = { total: 0, correct: 0 };
  let notes = 0;
  let lastPage: number | null = null;
  let lastSection: string | null = null;
  let subject = "book";

  for (let index = 0; index < history.length; index += 1) {
    const row = history[index]!;
    subject = row.subject || subject;
    const page = row.page;
    if (page !== null) {
      lastPage = page;
      if (row.section) lastSection = row.section;
    }
    if (row.verb === "page_view" && page !== null) {
      const entry = pages.get(page) ?? { views: 0, seconds: 0, section: null };
      entry.views += 1;
      if (row.section) entry.section = row.section;
      const next = history[index + 1];
      if (next) {
        const gap = seconds(next.ts) - seconds(row.ts);
        entry.seconds += Math.max(0, Math.min(gap, DWELL_CAP));
      }
      pages.set(page, entry);
    } else if (row.verb === "solve") {
      if (payloadOf(row).badge === "refused") solves.refused += 1;
      else solves.verified += 1;
    } else if (row.verb === "reveal" && page !== null) {
      reveals.set(page, (reveals.get(page) ?? 0) + 1);
    } else if (row.verb === "note_edit") {
      notes += 1;
    } else if (row.verb === "check") {
      checks.total += 1;
      if (payloadOf(row).correct === true) checks.correct += 1;
    }
  }

  const weak: Weak[] = [];
  for (const [page, entry] of pages) {
    if (reveals.has(page)) {
      weak.push([(reveals.get(page) ?? 0) * 2, page, entry.section, "answer revealed"]);
    }
  }
  for (const row of history) {
    if (row.verb !== "solve") continue;
    if (payloadOf(row).badge === "refused" && row.page !== null) {
      weak.push([3, row.page, pages.get(row.page)?.section ?? null, "refused once"]);
    }
  }
  const strongest = new Map<number, Weak>();
  for (const item of weak) {
    const current = strongest.get(item[1]);
    if (!current || item[0] > current[0]) strongest.set(item[1], item);
  }
  const weakPages: WeakPage[] = [...strongest.values()]
    .sort((a, b) => b[0] - a[0] || b[1] - a[1])
    .slice(0, 5)
    .map(([, page, section, reason]) => ({ page, section, reason }));

  return {
    session,
    subject,
    pages_visited: pages.size,
    study_seconds: Math.round(
      [...pages.values()].reduce((sum, entry) => sum + entry.seconds, 0),
    ),
    solves,
    reveals: [...reveals.values()].reduce((sum, value) => sum + value, 0),
    spots: foldSpots(history).size,
    notes,
    checks,
    last_page: lastPage,
    last_section: lastSection,
    weak_pages: weakPages,
    next_page: lastPage === null ? null : lastPage + 1,
  };
}

export async function context(
  session: string,
  limit = 5,
): Promise<LearnerContext> {
  const snapshot = await state(session);
  const history = await rows(session);
  const recent = history
    .filter((row) => ["solve", "note_edit", "spot_create"].includes(row.verb))
    .slice(-limit);
  const lines = [
    `Subject: ${snapshot.subject}`,
    `Now: page ${snapshot.last_page ?? 1}` +
      (snapshot.last_section ? ` — ${snapshot.last_section}` : ""),
    `Study time: ${Math.floor(snapshot.study_seconds / 60)} min across` +
      ` ${snapshot.pages_visited} page${snapshot.pages_visited === 1 ? "" : "s"}`,
    `Solves: ${snapshot.solves.verified} verified, ${snapshot.solves.refused} refused` +
      ` · reveals: ${snapshot.reveals} · spots: ${snapshot.spots}`,
  ];
  if (snapshot.checks.total) {
    lines.push(
      `Own answers: ${snapshot.checks.correct} correct of ${snapshot.checks.total} checked`,
    );
  }
  if (snapshot.weak_pages.length) {
    lines.push(
      "Weak: " +
        snapshot.weak_pages
          .map((item) => `page ${item.page} (${item.reason})`)
          .join("; "),
    );
  }
  if (recent.length) {
    lines.push("Recent work:");
    for (const row of recent) {
      const payload = payloadOf(row);
      const page = row.page ?? 0;
      if (row.verb === "solve") {
        const answer = text(payload.answer, text(payload.reason));
        lines.push(
          `- p${page}: ${row.object || "problem"} → ${answer}` +
            ` (${text(payload.badge, "?")}, ${number(payload.step_count)} steps)`,
        );
      } else if (row.verb === "note_edit") {
        lines.push(`- p${page}: note ${text(payload.note).replace(/\s+/g, " ").slice(0, 80)}`);
      } else {
        lines.push(`- p${page}: pinned a spot`);
      }
    }
  }
  if (snapshot.next_page) lines.push(`Next: page ${snapshot.next_page}`);
  return { session, state: snapshot, text: lines.join("\n") };
}
