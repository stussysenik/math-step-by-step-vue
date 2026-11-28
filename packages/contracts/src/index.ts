export type Mode = "clearest" | "fastest";
export type Badge = "verified" | "refused";

export type Step = {
  index: number;
  claim: string;
  check: string;
  tool: string;
  badge: "verified";
};

export type SolveResponse = {
  problem: string;
  mode: Mode;
  answer: string | null;
  steps: Step[];
  step_count: number;
  badge: Badge;
  reason?: string;
  engine_version?: string;
};

export type CheckResponse = {
  problem: string;
  answer: string;
  correct: boolean;
  expected: string | null;
  reason: string | null;
  badge: "checked" | "refused";
};

export type Problem = {
  id: string;
  topic: string;
  statement: string;
  source: { kind: string; pointer: string; license: string };
  concepts: string[];
  requires: string[];
  next: string[];
};

export type EventVerb =
  | "page_view"
  | "toc_jump"
  | "search"
  | "mode"
  | "spot_create"
  | "spot_delete"
  | "note_edit"
  | "solve"
  | "reveal"
  | "check"
  | "copy_prompt"
  | "copy_notes";

export type EventItem = {
  verb: EventVerb | string;
  ts?: string | undefined;
  page?: number | undefined;
  section?: string | undefined;
  object?: string | undefined;
  payload?: Record<string, unknown> | undefined;
};

export type EventBatch = {
  session: string;
  subject?: string | undefined;
  events: EventItem[];
};

export type EventReceipt = {
  accepted: number;
  dropped: number;
  reason?: string;
};

export type SolveResult = {
  badge?: string | null;
  step_count?: number;
  answer?: string | null;
  reason?: string | null;
};

export type Annotation = {
  id: string;
  page: number | null;
  x: number;
  y: number;
  note: string;
  problem: string;
  kind: string;
  book?: string | null;
  section: string | null;
  result: SolveResult | null;
  createdAt: number;
};

export type WeakPage = {
  page: number;
  section: string | null;
  reason: string;
};

export type LearnerState = {
  session: string;
  subject: string;
  pages_visited: number;
  study_seconds: number;
  solves: { verified: number; refused: number };
  reveals: number;
  spots: number;
  notes: number;
  checks: { total: number; correct: number };
  last_page: number | null;
  last_section: string | null;
  weak_pages: WeakPage[];
  next_page: number | null;
};

export type LearnerContext = {
  session: string;
  state: LearnerState;
  text: string;
};

export type BookListItem = {
  id: string;
  title: string;
  page_count: number;
  section_count: number;
  source: string;
};

export type BookMeta = {
  id: string;
  title: string;
  page_count: number;
  toc: { id: string; title: string; start: number; end: number; level: number }[];
};

export type BookPage = {
  book: string | null;
  page: number;
  text: string;
  section: string | null;
  section_id: string | null;
  section_number: string | null;
};

export type SearchHit = {
  page: number;
  section: string | null;
  snippet: string;
};

export type Prompt = {
  id: string;
  name: string;
  blurb: string;
  system: string;
};
