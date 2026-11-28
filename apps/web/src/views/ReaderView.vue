<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute } from "vue-router";
import type {
  Annotation,
  Badge,
  BookLine,
  BookLines,
  BookListItem,
  BookMeta,
  BookPage,
  DeckBuild,
  DeckCoverage,
  DeckItem,
  DeckSection,
  LearnerContext,
  LearnerState,
  LocatedHit,
  LocateResponse,
  Problem,
  Prompt,
  SolveResponse,
  Step,
} from "contracts";
import { api } from "../api.ts";
import { enabled } from "../features.ts";
import { buildTranscript, transcriptToText, type SourceEntry } from "../lib/transcript.ts";
import { flushEvents, session, track } from "../session.ts";

type ShelfState = "loading" | "empty" | "content" | "error";
type Tab = "study" | "steps" | "deck" | "tutor" | "progress";
type ReaderView = "page" | "transcript";
type StudyMode = "point" | "read" | "study" | "drill";
type AskIntent = "solve" | "explain" | "note";
type Kind = "equation" | "diff" | "integrate" | "ode";
type Point = { x: number; y: number };
type Cell = "v" | "r" | "";
type PlayerItem = {
  label: string;
  statement: string;
  steps: Step[];
  step_count: number;
  badge: Badge;
  reason: string | null | undefined;
};

const studyModes: { id: StudyMode; label: string }[] = [
  { id: "point", label: "Point" },
  { id: "read", label: "Read" },
  { id: "study", label: "Study" },
  { id: "drill", label: "Drill" },
];
const tabs: { id: Tab; label: string }[] = [
  { id: "study", label: "Study" },
  { id: "steps", label: "Steps" },
  { id: "deck", label: "Deck" },
  { id: "tutor", label: "Tutor" },
  { id: "progress", label: "Progress" },
];
const askIntents: { id: AskIntent; label: string }[] = [
  { id: "solve", label: "Solve" },
  { id: "explain", label: "Explain" },
  { id: "note", label: "Note" },
];
const kinds: Kind[] = ["equation", "diff", "integrate", "ode"];
const solveModes = ["clearest", "fastest"] as const;

const route = useRoute();
const searchRef = ref<HTMLInputElement | null>(null);
const frame = ref<HTMLElement | null>(null);

const shelf = ref<ShelfState>("loading");
const books = ref<BookListItem[]>([]);
const bookId = ref<string | null>(null);
const meta = ref<BookMeta | null>(null);
const page = ref(1);
const pageData = ref<BookPage | null>(null);
const pageLoading = ref(false);
const imageFailed = ref(false);
const error = ref<string | null>(null);
const importing = ref(false);

const query = ref("");
const hits = ref<LocatedHit[]>([]);
const located = ref<LocateResponse | null>(null);
const locating = ref(false);
const searchRefCount = ref(0);
const didSearch = ref(false);

const study = ref<StudyMode>("point");
const tab = ref<Tab>("study");
const readerView = ref<ReaderView>("page");
const workRef = ref<HTMLElement | null>(null);
const zoom = ref(1);

const lineMap = ref<BookLines | null>(null);
const selectedLines = ref<BookLine[]>([]);
const dragging = ref(false);
const dragStart = ref<Point>({ x: 0, y: 0 });
const ringLineId = ref<string | null>(null);
let ringTimer: number | undefined;

const composerOpen = ref(false);
const askQuestion = ref("");
const askIntent = ref<AskIntent>("solve");
const explainHits = ref<LocatedHit[]>([]);
const explainRefusal = ref<string | null>(null);

const playerItem = ref<PlayerItem | null>(null);
const stepIndex = ref(0);
const showAll = ref(false);

const coverage = ref<DeckCoverage[]>([]);
const coverageLoading = ref(false);
const deckSectionData = ref<DeckSection | null>(null);
const deckLoading = ref(false);
const deckError = ref<string | null>(null);
const building = ref(false);
const buildResult = ref<DeckBuild | null>(null);

const sectionProblems = ref<Problem[]>([]);
const annotations = ref<Annotation[]>([]);
const activeSpotId = ref<string | null>(null);
const noteText = ref("");
const problemText = ref("");
const kind = ref<Kind>("equation");
const solveMode = ref<(typeof solveModes)[number]>("clearest");
const answer = ref<SolveResponse | null>(null);
const solving = ref(false);
const solveError = ref<string | null>(null);

const prompts = ref<Prompt[]>([]);
const promptId = ref("socratic");

const learnerState = ref<LearnerState | null>(null);
const learnerContext = ref<LearnerContext | null>(null);

const toastText = ref("");
let toastTimer: number | undefined;
const copyTrace = ref("");
const pageTrace = ref("");

const pageSpots = computed(() =>
  annotations.value.filter((spot) => spot.page === page.value),
);
const activeSpot = computed(
  () => annotations.value.find((spot) => spot.id === activeSpotId.value) ?? null,
);
const sectionNumber = computed(() => pageData.value?.section_number ?? null);
const sectionId = computed(() => pageData.value?.section_id ?? null);
const transcript = computed(() =>
  enabled("data-transcript-parse") && lineMap.value?.available
    ? buildTranscript(
        lineMap.value.lines,
        annotations.value,
        page.value,
        sectionNumber.value,
      )
    : null,
);
const transcriptEntries = computed(() => transcript.value?.entries ?? []);
const activePrompt = computed(
  () => prompts.value.find((item) => item.id === promptId.value) ?? prompts.value[0] ?? null,
);
const selectedQuote = computed(() =>
  selectedLines.value.map((line) => line.text.trim()).filter(Boolean).join(" ").trim(),
);
const stepsText = computed(() =>
  answer.value
    ? answer.value.steps.map((step) => `${step.index}. ${step.claim} — ${step.check}`).join("\n")
    : "",
);
const promptText = computed(() => {
  const template = activePrompt.value?.system ?? "";
  const problem = problemText.value.trim() ? `Problem: ${problemText.value.trim()}\n\n` : "";
  return (
    problem +
    template
      .replace("{answer}", answer.value?.answer ?? answer.value?.reason ?? "Not solved yet")
      .replace("{steps}", stepsText.value || "No verified steps yet")
  );
});
const notesText = computed(() =>
  annotations.value
    .map((spot) => `p${spot.page ?? "?"} · ${spot.note || spot.problem}`)
    .filter((line) => line.length > 6)
    .join("\n"),
);
const coverageById = computed<Record<string, DeckCoverage | undefined>>(() =>
  Object.fromEntries(coverage.value.map((row) => [row.id, row])),
);
const playerSteps = computed(() => playerItem.value?.steps ?? []);
const playerStep = computed(() => playerSteps.value[stepIndex.value] ?? null);
const buildPct = computed(() => {
  if (buildResult.value?.total) {
    return Math.round((buildResult.value.done / buildResult.value.total) * 100);
  }
  if (!coverage.value.length) return 0;
  const done = coverage.value.filter((row) => row.verified + row.refused > 0).length;
  return Math.round((done / coverage.value.length) * 100);
});

function meterCells(row: DeckCoverage | undefined): Cell[] {
  if (!row) return [];
  const count = Math.min(Math.max(row.total, 1), 12);
  const verified = Math.min(row.verified, count);
  const refused = Math.min(row.refused, count - verified);
  return Array.from({ length: count }, (_, index) =>
    index < verified ? "v" : index < verified + refused ? "r" : "",
  );
}

function coverageText(id: string): string {
  const row = coverageById.value[id];
  return row ? `${row.verified + row.refused}/${row.total}` : "—";
}

function toast(message: string): void {
  if (!enabled("reader-panels-toasts")) return;
  toastText.value = message;
  if (toastTimer !== undefined) clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => (toastText.value = ""), 1400);
}

async function copyTranscript(): Promise<void> {
  if (!transcript.value) return;
  try {
    await navigator.clipboard.writeText(transcriptToText(transcript.value));
    copyTrace.value = "Copied";
  } catch {
    copyTrace.value = "Copy unavailable";
  }
}

function snippetParts(snippet: string): { text: string; hit: boolean }[] {
  const needle = query.value.trim();
  if (needle.length < 2) return [{ text: snippet, hit: false }];
  const lower = snippet.toLowerCase();
  const target = needle.toLowerCase();
  const parts: { text: string; hit: boolean }[] = [];
  let cursor = 0;
  let at = lower.indexOf(target, cursor);
  while (at >= 0) {
    if (at > cursor) parts.push({ text: snippet.slice(cursor, at), hit: false });
    parts.push({ text: snippet.slice(at, at + target.length), hit: true });
    cursor = at + target.length;
    at = lower.indexOf(target, cursor);
  }
  if (cursor < snippet.length) parts.push({ text: snippet.slice(cursor), hit: false });
  return parts;
}

async function refreshLearner(): Promise<void> {
  await flushEvents();
  if (enabled("data-learner-state")) {
    const [state, packet] = await Promise.all([
      api.learnerState(session.value),
      api.learnerContext(session.value),
    ]);
    learnerState.value = state;
    learnerContext.value = packet;
  }
  if (enabled("data-annotations-sync")) {
    annotations.value = (await api.annotations(session.value, bookId.value ?? undefined)).items;
  }
}

async function loadBooks(): Promise<void> {
  shelf.value = "loading";
  try {
    const result = await api.books();
    books.value = result.items;
    bookId.value = result.default ?? result.items[0]?.id ?? null;
    shelf.value = result.items.length ? "content" : "empty";
    if (enabled("reader-page-deep-link")) {
      const linked = Number(route.query.page);
      if (Number.isInteger(linked) && linked >= 1) page.value = linked;
    }
    if (bookId.value) await loadMeta();
    else annotations.value = [];
  } catch {
    shelf.value = "error";
  }
}

async function loadMeta(): Promise<void> {
  if (!bookId.value) return;
  error.value = null;
  try {
    meta.value = await api.bookMeta(bookId.value);
    page.value = Math.min(Math.max(page.value, 1), meta.value.page_count);
    await loadPage();
    await loadCoverage();
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Book unavailable";
  }
}

async function importPdf(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (!file) return;
  importing.value = true;
  error.value = null;
  try {
    const imported = await api.importBook(file);
    await loadBooks();
    bookId.value = imported.id;
    page.value = 1;
    await loadMeta();
    toast("Book imported");
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Import failed";
  } finally {
    importing.value = false;
    input.value = "";
  }
}

async function loadPage(): Promise<void> {
  if (!bookId.value) return;
  error.value = null;
  imageFailed.value = false;
  pageLoading.value = true;
  selectedLines.value = [];
  composerOpen.value = false;
  ringLineId.value = null;
  pageTrace.value = "";
  try {
    pageData.value = await api.bookPage(page.value, bookId.value);
    lineMap.value = await api.bookLines(page.value, bookId.value).catch(() => null);
    track({
      verb: "page_view",
      page: page.value,
      section: pageData.value.section ?? undefined,
      object: bookId.value,
    });
    await refreshLearner();
  } catch (cause) {
    pageData.value = null;
    lineMap.value = null;
    error.value = cause instanceof Error ? cause.message : "Page unavailable";
  } finally {
    pageLoading.value = false;
  }
}

async function loadCoverage(): Promise<void> {
  if (!bookId.value) return;
  coverageLoading.value = true;
  try {
    coverage.value = (await api.deckCoverage(bookId.value)).sections;
  } catch {
    coverage.value = [];
  } finally {
    coverageLoading.value = false;
  }
}

async function go(delta: number): Promise<void> {
  if (!meta.value) return;
  await jump(page.value + delta);
}

async function jump(target: number): Promise<void> {
  if (!meta.value) return;
  const next = Math.min(Math.max(Math.round(target) || 1, 1), meta.value.page_count);
  if (next === page.value) return;
  page.value = next;
  await loadPage();
}

function onPageInput(event: Event): void {
  void jump(Number((event.target as HTMLInputElement).value));
}

function pointAt(event: MouseEvent): Point | null {
  const box = frame.value?.getBoundingClientRect();
  if (!box || !box.width || !box.height) return null;
  return {
    x: (event.clientX - box.left) / box.width,
    y: (event.clientY - box.top) / box.height,
  };
}

function inDrag(line: BookLine, start: Point, end: Point): boolean {
  const left = Math.min(start.x, end.x);
  const right = Math.max(start.x, end.x);
  const top = Math.min(start.y, end.y);
  const bottom = Math.max(start.y, end.y);
  return line.x <= right && line.x + line.w >= left && line.y <= bottom && line.y + line.h >= top;
}

function stopDrag(): void {
  dragging.value = false;
  window.removeEventListener("mousemove", onDragMove);
  window.removeEventListener("mouseup", onDragEnd);
}

function startDrag(event: MouseEvent): void {
  if (!enabled("reader-page-line-drag")) return;
  if (study.value !== "point" || !lineMap.value?.available) return;
  if ((event.target as HTMLElement).closest(".pin")) return;
  const start = pointAt(event);
  if (!start) return;
  event.preventDefault();
  dragStart.value = start;
  dragging.value = true;
  selectedLines.value = lineMap.value.lines.filter((line) => inDrag(line, start, start));
  window.addEventListener("mousemove", onDragMove);
  window.addEventListener("mouseup", onDragEnd);
}

function onDragMove(event: MouseEvent): void {
  if (!dragging.value || !lineMap.value) return;
  const now = pointAt(event);
  if (!now) return;
  selectedLines.value = lineMap.value.lines.filter((line) => inDrag(line, dragStart.value, now));
}

function onDragEnd(event: MouseEvent): void {
  const selected = selectedLines.value.slice();
  stopDrag();
  if (selected.length > 1) {
    composerOpen.value = true;
    askQuestion.value = "";
    askIntent.value = "solve";
    return;
  }
  if (selected.length === 1) {
    const line = selected[0]!;
    void pinAt(line.x + line.w / 2, line.y + line.h / 2, line.text.trim());
    return;
  }
  const point = pointAt(event);
  if (point) void pinAt(point.x, point.y);
}

function flashRing(lineId: string): void {
  ringLineId.value = lineId;
  if (ringTimer !== undefined) clearTimeout(ringTimer);
  ringTimer = window.setTimeout(() => (ringLineId.value = null), 2000);
}

function showOnPage(entry: SourceEntry): void {
  readerView.value = "page";
  void nextTick(() => {
    workRef.value?.closest("main.view")?.scrollTo({ top: 0 });
  });
  if (!lineMap.value?.available) {
    pageTrace.value = "Line view unavailable";
    return;
  }
  flashRing(entry.id);
  pageTrace.value = `Ringed ${entry.ref}`;
}

async function pinSpot(event: MouseEvent): Promise<void> {
  if (study.value !== "study") return;
  if ((event.target as HTMLElement).closest(".pin")) return;
  const point = pointAt(event);
  if (!point) return;
  await pinAt(point.x, point.y);
}

async function pinAt(x: number, y: number, text?: string): Promise<void> {
  const id = `spot-${Date.now().toString(36)}`;
  trackSpot(
    {
      verb: "spot_create",
      page: page.value,
      section: pageData.value?.section ?? undefined,
      payload: {
        id,
        x,
        y,
        book: bookId.value,
        kind: kind.value,
        createdAt: Date.now(),
        ...(text ? { note: text } : {}),
      },
    },
    id,
  );
  await refreshLearner();
  selectSpot(id);
  toast("Spot pinned");
}

async function search(shift = false): Promise<void> {
  didSearch.value = true;
  const value = query.value.trim();
  if (value.length < 2) {
    hits.value = [];
    located.value = null;
    searchRefCount.value = 0;
    return;
  }
  locating.value = true;
  try {
    const result = await api.locate(value, bookId.value ?? undefined);
    located.value = result;
    hits.value = result.hits;
    searchRefCount.value = result.hits.length;
    track({
      verb: "search",
      page: page.value,
      payload: { query: value, kind: result.kind, hits: result.hits.length },
    });
    await flushEvents();
    const first = result.hits[0];
    if (!first) return;
    if (first.page !== page.value) await jump(first.page);
    if (!first.line) return;
    flashRing(first.line.id);
    if (shift) {
      selectedLines.value = [first.line];
      composerOpen.value = true;
      askQuestion.value = "";
      askIntent.value = "solve";
    }
  } catch {
    hits.value = [];
    located.value = null;
    searchRefCount.value = 0;
  } finally {
    locating.value = false;
  }
}

function onSearchKey(event: KeyboardEvent): void {
  if (event.key !== "Enter") return;
  event.preventDefault();
  void search(event.shiftKey);
}

function closeComposer(): void {
  composerOpen.value = false;
  selectedLines.value = [];
}

async function askWith(intent: AskIntent): Promise<void> {
  const quote = selectedQuote.value;
  if (!quote) return;
  askIntent.value = intent;
  const question = askQuestion.value.trim();
  if (intent === "solve") {
    problemText.value = question || quote;
    answer.value = null;
    solveError.value = null;
    const solved = await solve();
    if (solved) {
      openPlayer({
        label: "Selection",
        statement: problemText.value,
        steps: solved.steps,
        step_count: solved.step_count,
        badge: solved.badge,
        reason: solved.reason,
      });
    }
    closeComposer();
    return;
  }
  if (intent === "explain") {
    locating.value = true;
    explainHits.value = [];
    explainRefusal.value = null;
    try {
      const result = await api.locate(question || quote, bookId.value ?? undefined);
      explainHits.value = result.hits;
      explainRefusal.value = result.hits.length
        ? null
        : `Nothing located for “${question || quote}”`;
    } catch {
      explainRefusal.value = "Locator unavailable";
    } finally {
      locating.value = false;
      closeComposer();
      tab.value = "study";
    }
    return;
  }
  const line = selectedLines.value[selectedLines.value.length - 1];
  if (line) await pinAt(line.x + line.w / 2, line.y + line.h / 2, quote);
  closeComposer();
  tab.value = "study";
}

function openPlayer(item: PlayerItem): void {
  playerItem.value = item;
  stepIndex.value = 0;
  showAll.value = false;
  tab.value = "steps";
}

function step(delta: number): void {
  if (!playerItem.value) return;
  stepIndex.value = Math.min(
    Math.max(stepIndex.value + delta, 0),
    Math.max(playerItem.value.steps.length - 1, 0),
  );
}

function onPlayerKey(event: KeyboardEvent): void {
  if (event.key === "ArrowLeft") {
    event.stopPropagation();
    step(-1);
  } else if (event.key === "ArrowRight") {
    event.stopPropagation();
    step(1);
  } else if (event.key === "Escape") {
    event.stopPropagation();
    showAll.value = false;
  }
}

function openDeckItem(item: DeckItem): void {
  openPlayer({
    label: item.label,
    statement: item.statement,
    steps: item.steps,
    step_count: item.step_count,
    badge: item.badge,
    reason: item.reason,
  });
}

async function buildBook(): Promise<void> {
  if (!bookId.value || building.value) return;
  building.value = true;
  buildResult.value = null;
  track({ verb: "mode", page: page.value, payload: { build: "book" } });
  try {
    buildResult.value = await api.deckBuild(bookId.value);
    await loadCoverage();
    if (sectionId.value) {
      deckSectionData.value = await api
        .deckSection(sectionId.value, bookId.value)
        .catch(() => null);
    }
    toast(`Deck built · ${buildResult.value.done}/${buildResult.value.total}`);
  } catch {
    toast("Build failed");
  } finally {
    building.value = false;
  }
}

function openBook(id: string): void {
  page.value = 1;
  bookId.value = id;
}

function setZoom(value: number): void {
  zoom.value = Math.min(2, Math.max(0.5, Math.round(value * 4) / 4));
}

function setStudy(value: StudyMode): void {
  stopDrag();
  study.value = value;
  track({ verb: "mode", page: page.value, payload: { study: value } });
}

function trackSpot(event: EventItemLike, id: string): void {
  track({ ...event, object: id });
}

type EventItemLike = Parameters<typeof track>[0];

function selectSpot(id: string): void {
  activeSpotId.value = id;
  const spot = annotations.value.find((item) => item.id === id);
  noteText.value = spot?.note ?? "";
  problemText.value = spot?.problem ?? "";
  kind.value = (spot?.kind as Kind) ?? "equation";
  answer.value = null;
  solveError.value = null;
}

async function saveNote(): Promise<void> {
  const id = activeSpotId.value;
  if (!id) return;
  trackSpot(
    {
      verb: "note_edit",
      page: page.value,
      section: pageData.value?.section ?? undefined,
      payload: { id, note: noteText.value, problem: problemText.value },
    },
    id,
  );
  await refreshLearner();
}

async function deleteSpot(): Promise<void> {
  if (!enabled("reader-panels-delete-spot")) return;
  const id = activeSpotId.value;
  if (!id || !window.confirm("Delete this spot?")) return;
  trackSpot(
    {
      verb: "spot_delete",
      page: page.value,
      section: pageData.value?.section ?? undefined,
    },
    id,
  );
  await refreshLearner();
  activeSpotId.value = null;
  noteText.value = "";
  problemText.value = "";
  answer.value = null;
  toast("Spot deleted");
}

async function solve(): Promise<SolveResponse | null> {
  const problem = problemText.value.trim();
  if (!problem) return null;
  solving.value = true;
  solveError.value = null;
  answer.value = null;
  try {
    const result = await api.solve(problem, solveMode.value);
    answer.value = result;
    const id = activeSpotId.value ?? `solve-${Date.now().toString(36)}`;
    const common = {
      page: page.value,
      section: pageData.value?.section ?? undefined,
    };
    trackSpot(
      {
        verb: "solve",
        ...common,
        payload: {
          spot: id,
          problem,
          kind: kind.value,
          badge: result.badge,
          step_count: result.step_count,
          answer: result.answer ?? "",
          reason: result.reason ?? "",
        },
      },
      id,
    );
    track({ verb: "reveal", ...common, payload: { spot: id } });
    await refreshLearner();
    toast(result.badge === "verified" ? `Verified · ${result.step_count} steps` : "Refused");
    return result;
  } catch (cause) {
    solveError.value = cause instanceof Error ? cause.message : "Solver unavailable";
    return null;
  } finally {
    solving.value = false;
  }
}

async function copy(text: string, message: string, verb: "copy_notes" | "copy_prompt"): Promise<void> {
  try {
    await navigator.clipboard.writeText(text);
    toast(message);
  } catch {
    toast("Clipboard unavailable");
  }
  track({
    verb,
    page: page.value,
    section: pageData.value?.section ?? undefined,
  });
  await refreshLearner();
}

function useProblem(problem: Problem): void {
  problemText.value = problem.statement;
  answer.value = null;
  solveError.value = null;
}

function onKeydown(event: KeyboardEvent): void {
  if (!enabled("workspace-keyboard-shortcuts")) return;
  const target = event.target as HTMLElement;
  const typing = target.tagName === "INPUT" || target.tagName === "TEXTAREA";
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    searchRef.value?.focus();
    return;
  }
  if (composerOpen.value && !typing) {
    const key = event.key.toLowerCase();
    if (key === "s") void askWith("solve");
    else if (key === "e") void askWith("explain");
    else if (key === "n") void askWith("note");
    else if (event.key === "Escape") closeComposer();
    return;
  }
  if (event.key === "/" && !typing) {
    event.preventDefault();
    searchRef.value?.focus();
  } else if (event.key === "ArrowLeft" && !typing) {
    void go(-1);
  } else if (event.key === "ArrowRight" && !typing) {
    void go(1);
  } else if (event.key === "Escape") {
    target.blur?.();
  }
}

watch(sectionNumber, async (value) => {
  sectionProblems.value = value ? await api.problems(value).catch(() => []) : [];
});

watch([tab, sectionId], async ([active, id]) => {
  deckSectionData.value = null;
  deckError.value = null;
  if (active !== "deck" || !id || !bookId.value) return;
  deckLoading.value = true;
  try {
    deckSectionData.value = await api.deckSection(id, bookId.value);
  } catch {
    deckError.value = "Deck unavailable — build this section";
  } finally {
    deckLoading.value = false;
  }
});

watch(bookId, () => {
  hits.value = [];
  answer.value = null;
  void loadMeta();
});

onMounted(async () => {
  window.addEventListener("keydown", onKeydown);
  await loadBooks();
  await Promise.all([
    api.prompts().then((items) => (prompts.value = items)).catch(() => {}),
    refreshLearner(),
  ]);
});

onBeforeUnmount(() => {
  window.removeEventListener("keydown", onKeydown);
  stopDrag();
  if (ringTimer !== undefined) clearTimeout(ringTimer);
  if (toastTimer !== undefined) clearTimeout(toastTimer);
});
</script>

<template>
  <div class="reader">
    <header class="topbar">
      <div v-feature="'reader-page-book-identity'" class="book-title">{{ meta?.title ?? "Reader" }}</div>
      <label v-feature="'reader-page-locate'" class="locate" title="Locate anything">
        <span class="icon mono">⌘K</span>
        <input
          ref="searchRef"
          v-model="query"
          name="book-search"
          type="search"
          placeholder="§1.3 · p 41 · eq (7)"
          aria-label="Locate book"
          @keydown="onSearchKey"
        />
        <span v-if="located?.hits.length" class="resolved mono">p {{ located.hits[0]?.page }}</span>
      </label>
      <div class="segment" role="group" aria-label="Study mode">
        <button
          v-for="option in studyModes"
          :key="option.id"
          type="button"
          :class="{ active: study === option.id }"
          :aria-pressed="study === option.id"
          @click="setStudy(option.id)"
        >
          {{ option.label }}
        </button>
      </div>
      <div class="spacer"></div>
      <div v-feature="'reader-page-pager'" class="pager">
        <button type="button" class="iconbtn" aria-label="Previous page" @click="go(-1)">←</button>
        <input
          class="page-input mono"
          name="page"
          :value="page"
          aria-label="Page"
          @change="onPageInput"
        />
        <span class="micro mono">/ {{ meta?.page_count ?? 0 }}</span>
        <button type="button" class="iconbtn" aria-label="Next page" @click="go(1)">→</button>
      </div>
      <div v-feature="'reader-page-zoom'" class="zoom">
        <button type="button" class="iconbtn" aria-label="Zoom out" @click="setZoom(zoom - 0.25)">−</button>
        <span class="zoom-label mono">{{ Math.round(zoom * 100) }}%</span>
        <button type="button" class="iconbtn" aria-label="Zoom in" @click="setZoom(zoom + 0.25)">+</button>
      </div>
    </header>

    <div class="shell">
      <aside class="rail">
        <section class="block">
          <div class="block-head">
            <span class="micro">Shelf</span>
            <span class="count mono">{{ books.length }}</span>
          </div>
          <div v-if="shelf === 'loading'" class="message">Loading shelf</div>
          <div v-else-if="shelf === 'error'" class="message">
            <span>Shelf unavailable</span>
            <button type="button" class="ghost" @click="loadBooks">Retry</button>
          </div>
          <div v-else-if="shelf === 'empty'" class="message">No books yet</div>
          <template v-else>
            <div v-for="book in books" :key="book.id" v-feature="'reader-page-shelf-switch'" class="book-card">
              <div class="spine">{{ book.title.slice(0, 9) }}</div>
              <div>
                <h3>{{ book.title }}</h3>
                <p>
                  {{ book.page_count.toLocaleString() }} pages ·
                  {{ book.section_count }} sections
                </p>
                <button
                  v-if="book.id !== bookId"
                  type="button"
                  class="ghost"
                  @click="openBook(book.id)"
                >
                  Open
                </button>
              </div>
            </div>
          </template>
          <label v-feature="'reader-page-import-pdf'" class="ghost import">
            {{ importing ? "Importing" : "＋ Import PDF" }}
            <input name="pdf" type="file" accept="application/pdf" :disabled="importing" @change="importPdf" />
          </label>
        </section>

        <section v-feature="'reader-page-contents'" class="block">
          <div class="block-head">
            <span class="micro">Contents</span>
            <span class="count mono">{{ coverageLoading ? "…" : meta?.toc.length ?? 0 }}</span>
          </div>
          <div v-if="!meta" class="message">Contents unavailable</div>
          <nav v-else class="toc">
            <button
              v-for="entry in meta.toc"
              :key="entry.id"
              type="button"
              :data-level="entry.level"
              :class="{ active: page >= entry.start && page <= entry.end }"
              @click="jump(entry.start); track({ verb: 'toc_jump', page: entry.start, section: entry.title, object: bookId ?? undefined })"
            >
              <span class="t">{{ entry.title }}</span>
              <span v-feature="'reader-page-coverage-meters'" class="sub">
                <span
                  v-if="coverageById[entry.id]"
                  class="meter"
                  :aria-label="`${coverageText(entry.id)} examples resolved`"
                >
                  <i v-for="(cell, index) in meterCells(coverageById[entry.id])" :key="index" :class="cell"></i>
                </span>
                <span class="p mono">{{ coverageText(entry.id) }}</span>
              </span>
            </button>
          </nav>
        </section>

        <section v-feature="'reader-page-find-rail'" class="block">
          <div class="block-head">
            <span class="micro">Find · {{ located?.kind ?? "text" }}</span>
            <span class="count mono">{{ searchRefCount }}</span>
          </div>
          <div v-if="!didSearch" class="message">Enter a reference and press Return</div>
          <div v-else-if="locating" class="message">Locating</div>
          <div v-else-if="!hits.length" class="message">No matches</div>
          <div v-else class="results">
            <button
              v-for="(hit, index) in hits"
              :key="`${hit.page}-${index}`"
              type="button"
              class="hit"
              @click="jump(hit.page); hit.line && flashRing(hit.line.id)"
            >
              <span class="micro mono">p{{ hit.page }} · {{ hit.section ?? "—" }}</span>
              <span class="snip">
                <template v-for="(part, partIndex) in snippetParts(hit.snippet)" :key="partIndex">
                  <mark v-if="part.hit">{{ part.text }}</mark>
                  <template v-else>{{ part.text }}</template>
                </template>
              </span>
            </button>
          </div>
        </section>
      </aside>

      <main ref="workRef" class="work">
        <div class="stage-head">
          <span class="section-title">{{ pageData?.section ?? "Reader" }}</span>
          <div class="head-right">
            <div v-feature="'reader-page-transcript'" class="segment" role="group" aria-label="Reader view">
              <button
                type="button"
                :class="{ active: readerView === 'page' }"
                :aria-pressed="readerView === 'page'"
                @click="readerView = 'page'"
              >
                Page
              </button>
              <button
                type="button"
                :class="{ active: readerView === 'transcript' }"
                :aria-pressed="readerView === 'transcript'"
                @click="readerView = 'transcript'"
              >
                Transcript
              </button>
            </div>
            <span class="folio mono">p {{ page }} / {{ meta?.page_count ?? 0 }}</span>
          </div>
        </div>

        <div v-if="error" class="message error">{{ error }}</div>
        <div v-else-if="pageLoading" class="message">Loading page</div>
        <div v-else-if="!pageData" class="message">Page unavailable</div>
        <div
          v-else-if="readerView === 'transcript' && !transcript"
          class="message"
        >
          {{ enabled("data-transcript-parse") ? "Transcript unavailable — import the PDF again to enable line parsing" : "Transcript parsing disabled" }}
        </div>
        <div v-else-if="readerView === 'transcript'" class="transcript">
          <div class="section-mark">
            <span class="section-num mono">
              {{ sectionNumber ? `§${sectionNumber}` : "§—" }}
            </span>
            <span class="section-name">{{ pageData.section ?? "" }}</span>
          </div>
          <div class="stream">
            <article
              v-for="entry in transcriptEntries"
              :key="entry.id"
              class="entry"
              :class="{ note: entry.kind === 'note' }"
            >
              <button
                v-if="entry.kind === 'source'"
                v-feature="'reader-page-show-on-page'"
                type="button"
                class="ref mono"
                :title="`Show on page · ${entry.ref}`"
                :aria-label="`Show on page, ${entry.ref}`"
                @click="showOnPage(entry)"
              >
                {{ entry.ref }} <span class="ref-arrow" aria-hidden="true">↗</span>
              </button>
              <div v-else class="ref mono">{{ entry.ref }}</div>
              <div class="entry-body">
                <div class="role">{{ entry.kind === "note" ? "NOTE" : "SOURCE" }}</div>
                <template v-if="entry.kind === 'source'">
                  <template v-for="(part, index) in entry.segments" :key="index">
                    <span v-if="part.equation" class="equation mono">{{ part.text }}</span>
                    <div v-else class="body" :class="{ heading: part.heading }">
                      {{ part.text }}
                    </div>
                  </template>
                </template>
                <template v-else>
                  <div class="body">{{ entry.text }}</div>
                  <div v-if="entry.quote" class="quote mono">{{ entry.quote }}</div>
                </template>
              </div>
            </article>
          </div>
          <div class="stream-foot">
            <span>Local parse · no model call</span>
            <span class="mono">
              SOURCE {{ transcript?.sourceCount ?? 0 }} · NOTE {{ transcript?.noteCount ?? 0 }}
            </span>
            <button type="button" class="ghost" @click="copyTranscript">
              Copy transcript
            </button>
            <span v-if="copyTrace" class="trace mono" aria-live="polite">
              {{ copyTrace }}
            </span>
          </div>
        </div>
        <div v-else class="page-frame">
          <div ref="frame" class="page-zoom" :style="{ transform: `scale(${zoom})` }">
            <img
              v-if="!imageFailed"
              v-feature="'reader-page-page-image'"
              :src="api.pageImage(page, bookId ?? undefined)"
              :alt="`Page ${page}`"
              @error="imageFailed = true"
            />
            <p v-else v-feature="'reader-page-text-fallback'" class="page-text">{{ pageData.text }}</p>
            <div
              v-feature="'reader-page-spot-pinning'"
              class="pin-layer"
              :class="{ armed: study === 'study' }"
              :style="{ opacity: study === 'read' && enabled('reader-page-read-dimming') ? 0.35 : 1 }"
              @click="pinSpot"
            >
              <button
                v-for="(spot, index) in pageSpots"
                :key="spot.id"
                type="button"
                class="pin"
                :class="{ note: !spot.problem, active: spot.id === activeSpotId }"
                :style="{ left: `${spot.x * 100}%`, top: `${spot.y * 100}%` }"
                :aria-label="`Spot ${index + 1}`"
                @click="selectSpot(spot.id)"
              >
                {{ index + 1 }}
              </button>
            </div>
            <div
              v-if="lineMap?.available"
              v-feature="'reader-page-line-highlight'"
              class="line-layer"
              :class="{ armed: study === 'point' }"
              @mousedown="startDrag"
            >
              <div
                v-for="line in lineMap.lines"
                :key="line.id"
                class="line-box"
                :class="{
                  selected: selectedLines.some((item) => item.id === line.id),
                  ring: ringLineId === line.id,
                }"
                :style="{
                  left: `${line.x * 100}%`,
                  top: `${line.y * 100}%`,
                  width: `${line.w * 100}%`,
                  height: `${line.h * 100}%`,
                }"
                :title="line.text"
              ></div>
            </div>
          </div>
          <div v-if="composerOpen" v-feature="'reader-ask-ask-composer'" class="askbar">
            <div class="row1">
              <span class="micro">Ask about {{ selectedLines.length }} line{{ selectedLines.length === 1 ? "" : "s" }}</span>
              <span v-feature="'reader-ask-quote'" class="quote mono">{{ selectedQuote }}</span>
              <button type="button" class="ghost" aria-label="Dismiss composer" @click="closeComposer">×</button>
            </div>
            <div class="row2">
              <label class="askline">
                <input
                  v-model="askQuestion"
                  name="ask"
                  aria-label="Question"
                  placeholder="Question or expression"
                  @keydown.enter.prevent="askWith(askIntent)"
                  @keydown.esc="closeComposer"
                />
              </label>
              <button
                v-for="intent in askIntents"
                :key="intent.id"
                v-feature="'reader-ask-intent-chips'"
                type="button"
                class="chip"
                :class="{ active: askIntent === intent.id }"
                @click="askIntent = intent.id"
              >
                {{ intent.label }}
              </button>
              <button type="button" class="primary" :disabled="locating" @click="askWith(askIntent)">Ask ↵</button>
            </div>
          </div>
        </div>
        <div v-feature="'reader-page-provenance-trace'" class="stage-foot">
          <span>
            {{
              lineMap?.available
                ? "Drag across a line to ask · ⌘K to locate · ←/→ to step"
                : "Import the PDF again to enable pointing"
            }}
          </span>
          <span class="mono" aria-live="polite">
            {{ pageTrace || "local forge · 150 dpi" }}
          </span>
        </div>
      </main>

      <aside class="state">
        <div v-feature="'reader-panels-panel-tabs'" class="tabs" role="tablist">
          <button
            v-for="item in tabs"
            :key="item.id"
            type="button"
            role="tab"
            :aria-selected="tab === item.id"
            :class="{ active: tab === item.id }"
            @click="tab = item.id"
          >
            {{ item.label }}
          </button>
        </div>

        <section v-show="tab === 'study'" v-feature="'reader-panels-study-panel'" class="panel" role="tabpanel">
          <div v-if="explainHits.length || explainRefusal" v-feature="'reader-ask-explain-hits'" class="answer-card">
            <div class="head">
              <span class="label">Located · {{ pageData?.section ?? "Book" }}</span>
              <span class="src mono">p {{ page }}</span>
            </div>
            <div v-if="explainRefusal" v-feature="'reader-ask-refusal-card'" class="a">{{ explainRefusal }}</div>
            <div v-else v-for="(hit, index) in explainHits" :key="index" class="a">
              <button type="button" class="ghost" @click="jump(hit.page); hit.line && flashRing(hit.line.id)">p {{ hit.page }}</button>
              — {{ hit.snippet }}
            </div>
            <div class="acts">
              <button type="button" class="chip" @click="tab = 'steps'">Steps</button>
              <button type="button" class="ghost" @click="explainHits = []; explainRefusal = null">Dismiss</button>
            </div>
          </div>

          <div v-feature="'reader-panels-section-problems'" class="block-head">
            <span class="micro">Section problems</span>
            <span class="count mono">{{ sectionProblems.length }}</span>
          </div>
          <div v-if="!sectionProblems.length" v-feature="'reader-panels-section-problems'" class="message">
            No authored problems for this section
          </div>
          <div v-else v-feature="'reader-panels-section-problems'" class="chips">
            <button
              v-for="problem in sectionProblems"
              :key="problem.id"
              type="button"
              class="chip"
              @click="useProblem(problem)"
            >
              {{ problem.topic.split(" · ").pop() }}
            </button>
          </div>

          <div class="block-head">
            <span class="micro">
              {{ activeSpot ? `Spot · ${activeSpot.kind}` : "New spot" }}
            </span>
            <button v-if="activeSpot" v-feature="'reader-panels-delete-spot'" type="button" class="ghost" @click="deleteSpot">Delete</button>
          </div>
          <label v-feature="'reader-panels-note-editor'" class="field">
            <span class="micro">Note</span>
            <textarea v-model="noteText" name="note" rows="2" @change="saveNote"></textarea>
          </label>
          <label v-feature="'reader-panels-note-editor'" class="field">
            <span class="micro">Problem</span>
            <textarea v-model="problemText" name="problem" rows="3"></textarea>
          </label>
          <div v-feature="'reader-ask-problem-kinds'" class="chips">
            <button
              v-for="item in kinds"
              :key="item"
              type="button"
              class="chip"
              :class="{ active: kind === item }"
              @click="kind = item"
            >
              {{ item }}
            </button>
          </div>
          <div class="row">
            <div v-feature="'reader-ask-solve-modes'" class="chips">
              <button
                v-for="item in solveModes"
                :key="item"
                type="button"
                class="chip"
                :class="{ active: solveMode === item }"
                @click="solveMode = item"
              >
                {{ item }}
              </button>
            </div>
            <button type="button" class="primary" :disabled="solving || !problemText.trim()" @click="solve">
              {{ solving ? "Verifying" : "Solve" }}
            </button>
          </div>

          <div v-if="solveError" class="message error">{{ solveError }}</div>
          <div v-else-if="answer && (answer.badge !== 'refused' || enabled('reader-ask-refusal-card'))" class="answer" :class="{ refused: answer.badge === 'refused' }">
            <div class="res">
              <strong>{{ answer.answer ?? answer.reason ?? "No answer" }}</strong>
              <span class="micro mono">{{ answer.step_count }} steps · {{ answer.badge }}</span>
            </div>
            <div v-for="stepItem in answer.steps" :key="stepItem.index" class="step">
              <span class="n mono">{{ stepItem.index }}</span>
              <span>{{ stepItem.claim }} — {{ stepItem.check }}</span>
            </div>
            <p v-if="answer.badge === 'refused'" class="hint">{{ answer.reason }}</p>
            <button
              v-if="answer.steps.length"
              type="button"
              class="ghost"
              @click="openPlayer({ label: 'Verified answer', statement: problemText, steps: answer!.steps, step_count: answer!.step_count, badge: answer!.badge, reason: answer!.reason })"
            >
              Walk through →
            </button>
          </div>
          <p v-else class="hint">
            A full verified answer appears here. Drag a line on the page to ask, or pin a problem in Study mode.
          </p>

          <div v-feature="'reader-panels-spot-list'" class="spot-list">
            <div class="block-head">
              <span class="micro">
                {{ pageSpots.length }} spots · {{ pageSpots.filter((spot) => spot.note).length }} notes
              </span>
              <button v-feature="'reader-panels-copy-notes'" type="button" class="ghost" @click="copy(notesText, 'Notes copied', 'copy_notes')">
                Copy notes
              </button>
            </div>
            <div v-if="!pageSpots.length" class="empty">No spots on this page</div>
            <button
              v-for="(spot, index) in pageSpots"
              :key="spot.id"
              type="button"
              class="spot-row"
              :class="{ active: spot.id === activeSpotId }"
              @click="selectSpot(spot.id)"
            >
              <span class="dot">{{ index + 1 }}</span>
              <span class="txt">{{ spot.problem || spot.note || "Empty spot" }}</span>
              <span class="micro mono">p{{ spot.page }}</span>
            </button>
          </div>
        </section>

        <section v-show="tab === 'steps'" class="panel" role="tabpanel">
          <div v-if="!playerItem" class="message">Solve or open a deck item to walk its steps</div>
          <template v-else>
            <div v-feature="'reader-panels-step-player'" class="player" tabindex="0" @keydown="onPlayerKey">
              <div class="head">
                <span class="label">{{ playerItem.label }} · {{ playerItem.badge }}</span>
                <span class="count">{{ Math.min(stepIndex + 1, playerItem.step_count) }} <small>/ {{ playerItem.step_count }}</small></span>
              </div>
              <div class="title">{{ playerItem.statement }}</div>
              <template v-if="playerItem.badge === 'refused'">
                <div class="claim">Refused</div>
                <div class="check">{{ playerItem.reason ?? "No verified steps" }}</div>
              </template>
              <template v-else-if="playerStep">
                <div class="claim">{{ playerStep.claim }}</div>
                <div class="check">{{ playerStep.check }} <span class="tool mono">{{ playerStep.tool }}</span></div>
              </template>
              <div class="dots">
                <i
                  v-for="number in playerItem.step_count"
                  :key="number"
                  :class="number - 1 < stepIndex ? 'done' : number - 1 === stepIndex ? 'now' : ''"
                ></i>
              </div>
              <div class="row">
                <button type="button" class="navbtn" :disabled="stepIndex === 0" @click="step(-1)">← Prev</button>
                <button type="button" class="navbtn primary2" :disabled="!playerStep || stepIndex >= playerItem.step_count - 1" @click="step(1)">Next →</button>
                <span class="spacer"></span>
                <button v-feature="'reader-panels-show-all-steps'" type="button" class="ghost" @click="showAll = !showAll">{{ showAll ? "Hide all" : "Show all" }}</button>
              </div>
              <p v-if="playerStep && stepIndex < playerItem.step_count - 1" class="hint">
                Next: {{ playerItem.steps[stepIndex + 1]?.claim }}
              </p>
            </div>
            <div v-if="showAll" v-feature="'reader-panels-show-all-steps'" class="steps-list">
              <div class="block-head"><span class="micro">All steps</span><span class="count mono">{{ playerItem.step_count }}</span></div>
              <button
                v-for="item in playerItem.steps"
                :key="item.index"
                type="button"
                :class="{ current: item.index - 1 === stepIndex }"
                @click="stepIndex = item.index - 1"
              >
                <span class="n mono">{{ item.index }}</span>
                <span>{{ item.claim }}</span>
                <span class="s">{{ item.index - 1 === stepIndex ? "←" : "✓" }}</span>
              </button>
            </div>
          </template>
        </section>

        <section v-show="tab === 'deck'" class="panel" role="tabpanel">
          <div class="block-head">
            <span class="micro">Step deck · {{ pageData?.section_number ?? "—" }}</span>
            <span class="count mono">{{ coverageText(sectionId ?? "") }}</span>
          </div>
          <div v-if="deckLoading" class="message">Loading deck</div>
          <div v-else-if="deckError" class="message">{{ deckError }}</div>
          <div v-else-if="!sectionId" class="message">Open a page inside a section</div>
          <div v-else-if="!deckSectionData?.items.length" class="message">No worked examples in this section</div>
          <div v-else v-feature="'reader-panels-deck-examples'" class="deck">
            <button
              v-for="item in deckSectionData.items"
              :key="item.id"
              type="button"
              class="card"
              :class="{ refused: item.badge === 'refused' }"
              @click="openDeckItem(item)"
            >
              <span class="lab">{{ item.label }}</span>
              <span class="meta mono">{{ item.badge === "refused" ? "refused" : `${item.step_count} steps` }}</span>
              <span class="name">{{ item.statement }}</span>
              <span v-if="item.badge === 'refused'" class="why">Refused: {{ item.reason }}</span>
            </button>
          </div>
          <div v-feature="'reader-panels-build-book'" class="build">
            <div class="meta">
              <span>
                Build book ·
                {{ buildResult ? `${buildResult.done} / ${buildResult.total} sections` : "cached deck" }}
              </span>
              <span class="mono">{{ buildPct }}%</span>
            </div>
            <div class="bar"><i :style="{ width: `${buildPct}%` }"></i></div>
            <button type="button" class="ghost" :disabled="building" @click="buildBook">
              {{ building ? "Building" : "Build book" }}
            </button>
          </div>
        </section>

        <section v-show="tab === 'tutor'" class="panel" role="tabpanel">
          <div class="micro">Prompt mode</div>
          <div v-if="!prompts.length" class="message">Prompt registry unavailable</div>
          <div v-else v-feature="'reader-ask-prompt-selection'" class="chips">
            <button
              v-for="item in prompts"
              :key="item.id"
              type="button"
              class="chip"
              :class="{ active: item.id === promptId }"
              :title="item.blurb"
              @click="promptId = item.id"
            >
              {{ item.name }}
            </button>
          </div>
          <p class="hint">The prompt shapes explanation. The answer stays engine-verified.</p>
          <pre class="prompt">{{ promptText }}</pre>
          <button
            v-feature="'reader-panels-tutor-copy'"
            type="button"
            class="primary"
            @click="copy(promptText, 'Prompt + answer copied', 'copy_prompt')"
          >
            Copy prompt + answer
          </button>
        </section>

        <section v-show="tab === 'progress'" class="panel" role="tabpanel">
          <div class="micro">Session packet</div>
          <div v-feature="'reader-panels-progress-stats'" class="stats">
            <div class="stat">
              <b>{{ learnerState?.pages_visited ?? 0 }}</b>
              <span>pages visited</span>
            </div>
            <div class="stat">
              <b>{{ Math.round((learnerState?.study_seconds ?? 0) / 60) }}m</b>
              <span>study time</span>
            </div>
            <div class="stat">
              <b>{{ learnerState?.solves.verified ?? 0 }} / {{ learnerState?.solves.refused ?? 0 }}</b>
              <span>verified / refused</span>
            </div>
            <div class="stat">
              <b>{{ learnerState?.spots ?? 0 }} · {{ learnerState?.notes ?? 0 }}</b>
              <span>spots · notes</span>
            </div>
          </div>
          <div v-feature="'reader-panels-weak-pages'" class="block-head">
            <span class="micro">Needs another pass</span>
            <span class="count mono">{{ learnerState?.weak_pages.length ?? 0 }}</span>
          </div>
          <div v-if="!learnerState?.weak_pages.length" v-feature="'reader-panels-weak-pages'" class="message">No weak pages yet</div>
          <div v-else v-feature="'reader-panels-weak-pages'" class="chips">
            <button
              v-for="item in learnerState.weak_pages"
              :key="item.page"
              type="button"
              class="chip"
              @click="jump(item.page)"
            >
              p{{ item.page }} · {{ item.reason }}
            </button>
          </div>
          <pre class="prompt">{{ learnerContext?.text ?? "No session events yet — open a page to start the packet." }}</pre>
          <button
            v-feature="'reader-panels-copy-packet'"
            type="button"
            class="ghost"
            @click="copy(learnerContext?.text ?? '', 'Packet copied', 'copy_prompt')"
          >
            Copy packet
          </button>
        </section>
      </aside>
    </div>

    <div v-feature="'reader-panels-toasts'" class="toast" :class="{ show: toastText }">{{ toastText }}</div>
  </div>
</template>

<style scoped>
:root {
  --serif: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
}

.reader * { box-sizing: border-box; }
.reader {
  min-height: 100vh;
  background: var(--paper);
  color: var(--ink);
  font: 400 var(--text-body)/var(--leading-body) -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}
.reader button, .reader input, .reader textarea { font: inherit; color: inherit; }
.reader button { cursor: pointer; }
.reader button:disabled { cursor: default; opacity: 0.5; }
.mono { font-family: "SF Mono", ui-monospace, Menlo, Consolas, monospace; font-variant-numeric: tabular-nums; }
.micro { font-size: var(--text-micro); color: var(--ink-secondary); letter-spacing: 0.06em; text-transform: uppercase; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

.topbar {
  height: var(--space-7);
  border-bottom: var(--line) solid var(--hairline);
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 0 var(--space-4);
  background: var(--raised);
  position: sticky;
  top: 0;
  z-index: var(--z-sticky);
}
.book-title { font-size: var(--text-chrome); color: var(--ink-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 260px; }
.locate { flex: 1; max-width: 330px; height: var(--row); display: flex; align-items: center; gap: var(--gutter); border: var(--line) solid var(--hairline); border-radius: var(--radius-md); background: var(--paper); padding: 0 var(--gutter); }
.locate .icon { font-size: var(--text-micro); color: var(--ink-secondary); }
.locate input { flex: 1; min-width: 0; border: 0; outline: 0; background: transparent; font-size: var(--text-chrome); }
.locate .resolved { display: inline-flex; align-items: center; height: var(--space-4); padding: 0 var(--space-1); border: var(--line) solid var(--accent); border-radius: var(--radius-sm); background: var(--accent-soft); color: var(--accent); font-size: var(--text-micro); white-space: nowrap; }
.segment { display: flex; border: var(--line) solid var(--hairline); border-radius: var(--radius-md); overflow: hidden; height: var(--row); }
.segment button { border: 0; background: transparent; padding: 0 var(--space-3); font-size: var(--text-chrome); color: var(--ink-secondary); }
.segment button + button { border-left: var(--line) solid var(--hairline); }
.segment button.active { background: var(--accent-soft); color: var(--accent); }
.spacer { flex: 1; }
.pager, .zoom { display: flex; align-items: center; gap: var(--space-1); }
.iconbtn { width: var(--row); height: var(--row); border: var(--line) solid var(--hairline); border-radius: var(--radius-md); background: var(--paper); display: grid; place-items: center; font-size: var(--text-chrome); }
.iconbtn:hover { border-color: var(--accent); color: var(--accent); }
.page-input { width: 56px; height: var(--row); border: var(--line) solid var(--hairline); border-radius: var(--radius-md); background: var(--paper); text-align: center; font-size: var(--text-chrome); }
.zoom-label { min-width: 44px; text-align: center; font-size: var(--text-chrome); color: var(--ink-secondary); }

.shell { display: grid; grid-template-columns: var(--rail) minmax(0, 1fr) 320px; gap: var(--space-4); max-width: var(--layout-max); margin: 0 auto; padding: var(--space-4); align-items: start; }
.rail, .state { display: flex; flex-direction: column; gap: var(--space-4); min-width: 0; }
.block { display: flex; flex-direction: column; gap: var(--gutter); min-width: 0; }
.block-head { display: flex; align-items: center; justify-content: space-between; gap: var(--gutter); height: var(--row); border-bottom: var(--line) solid var(--hairline); }
.block-head .count { font-size: var(--text-micro); color: var(--ink-secondary); }
.message { font-size: var(--text-chrome); color: var(--ink-secondary); line-height: var(--leading-chrome); }
.message.error { color: var(--refused); }

.book-card { border: var(--line) solid var(--accent); border-radius: var(--radius-md); background: var(--accent-soft); padding: var(--space-3); display: grid; grid-template-columns: var(--space-6) 1fr; gap: var(--gutter); align-items: start; }
.spine { width: var(--space-6); height: var(--space-8); border-radius: var(--radius-sm); background: var(--ink); color: var(--paper); display: grid; place-items: end center; padding-bottom: var(--space-1); font: 600 var(--text-micro)/var(--leading-micro) var(--serif); writing-mode: vertical-rl; transform: rotate(180deg); }
.book-card h3 { margin: 0; font: 600 var(--text-chrome)/var(--leading-chrome) var(--serif); }
.book-card p { margin: 0; font-size: var(--text-micro); color: var(--ink-secondary); line-height: var(--leading-micro); }
.ghost { border: 0; background: transparent; font-size: var(--text-micro); color: var(--accent); padding: 0; }
.ghost.import { display: inline-flex; align-items: center; cursor: pointer; }
.ghost.import input { display: none; }

.toc { display: flex; flex-direction: column; gap: var(--space-1); max-height: 344px; overflow: auto; }
.toc button { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: var(--gutter); width: 100%; min-height: var(--row); padding: 0 var(--gutter); border: var(--line) solid transparent; border-radius: var(--radius-md); background: transparent; text-align: left; font-size: var(--text-chrome); }
.toc button:hover { background: var(--surface); }
.toc button.active { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }
.toc button .t { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.toc .sub { display: flex; align-items: center; gap: var(--gutter); }
.toc .p { font-size: var(--text-micro); color: var(--ink-secondary); }
.toc button[data-level="2"] .t { padding-left: var(--space-3); }
.toc button[data-level="3"] .t { padding-left: var(--space-5); color: var(--ink-secondary); }
.meter { display: inline-flex; height: 6px; }
.meter i { width: 3px; background: var(--hairline); border-radius: 1px; }
.meter i.v { background: var(--verified); }
.meter i.r { background: var(--refused); }

.results { display: flex; flex-direction: column; gap: var(--space-1); }
.hit { display: flex; flex-direction: column; gap: var(--space-1); width: 100%; padding: var(--gutter); border: var(--line) solid transparent; border-radius: var(--radius-md); background: transparent; text-align: left; }
.hit:hover { background: var(--surface); border-color: var(--hairline); }
.hit .snip { font-size: var(--text-chrome); color: var(--ink-secondary); line-height: var(--leading-chrome); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.hit mark { background: var(--accent-soft); color: var(--accent); }

.work { min-width: 0; display: flex; flex-direction: column; gap: var(--gutter); }
.stage-head { display: flex; align-items: baseline; justify-content: space-between; gap: var(--gutter); min-height: var(--row); }
.head-right { display: flex; align-items: center; gap: var(--space-4); }
.section-title { font: 600 var(--text-lead)/var(--leading-lead) var(--serif); }
.folio { font-size: var(--text-micro); color: var(--ink-secondary); white-space: nowrap; }
@media (max-width: 480px) {
  .stage-head { flex-wrap: wrap; }
  .head-right { width: 100%; justify-content: space-between; }
}
@media (pointer: coarse) {
  .locate .icon { display: none; }
}

.transcript { width: min(100%, 720px); margin: 0 auto; }
.section-mark { display: flex; align-items: baseline; gap: var(--space-2); padding-bottom: var(--space-3); border-bottom: var(--line) solid var(--hairline); }
.section-num { font-size: var(--text-micro); color: var(--accent); }
.section-name { font-size: var(--text-chrome); color: var(--ink-secondary); }
.stream { display: block; }
.entry { display: grid; grid-template-columns: 72px minmax(0, 1fr); gap: var(--space-4); padding: var(--space-4) 0; border-bottom: var(--line) solid var(--hairline); }
.ref { font-size: var(--text-micro); line-height: var(--leading-micro); color: var(--ink-tertiary); text-align: right; padding-top: var(--line); }
button.ref { width: 100%; border: 0; padding: var(--line) 0 0; background: transparent; cursor: pointer; }
.ref-arrow { opacity: 0; transition: opacity var(--dur) var(--ease); }
button.ref:hover, button.ref:focus-visible { color: var(--accent); }
button.ref:hover .ref-arrow, button.ref:focus-visible .ref-arrow { opacity: 1; }
@media (hover: none) { .ref-arrow { opacity: 1; } }
@media (pointer: coarse) {
  button.ref,
  .segment button,
  .tabs button,
  .chip,
  .ghost,
  .locate input { min-height: var(--touch); }

  .chip,
  .iconbtn { min-width: var(--touch); flex: none; }
}
.role { font-size: var(--text-micro); line-height: var(--leading-micro); letter-spacing: 0.08em; color: var(--ink-tertiary); margin-bottom: var(--space-1); }
.body { font-size: var(--text-body); line-height: var(--leading-body); color: var(--ink); }
.heading { font-weight: 600; letter-spacing: 0.01em; }
.equation { font-family: "SF Mono", ui-monospace, Menlo, monospace; font-size: var(--text-chrome); line-height: var(--leading-micro); color: var(--ink-secondary); background: var(--surface); padding: var(--space-1) var(--space-2); border-radius: var(--radius-md); display: inline-block; margin: var(--space-1) 0; }
.entry.note .body { border-left: 2px solid var(--accent); padding-left: var(--space-3); }
.entry.note .role { color: var(--accent); }
.quote { font-size: var(--text-micro); color: var(--ink-tertiary); margin-top: var(--space-1); }
.stream-foot { display: flex; align-items: center; flex-wrap: wrap; gap: var(--space-3); padding-top: var(--space-4); font-size: var(--text-micro); color: var(--ink-secondary); }
.trace { color: var(--ink-tertiary); }
.page-frame { position: relative; margin: 0 auto; width: min(100%, 560px); border: var(--line) solid var(--hairline); border-radius: var(--radius-sm); background: var(--raised); box-shadow: 0 var(--space-2) var(--space-5) oklch(0.25 0.01 80 / 0.1); overflow: hidden; }
.page-zoom { transform-origin: top left; transition: transform var(--dur) var(--ease); }
.page-frame img { display: block; width: 100%; height: auto; }
.page-text { margin: 0; padding: var(--space-4); white-space: pre-wrap; font-size: var(--text-body); line-height: 1.7; }
.pin-layer { position: absolute; inset: 0; pointer-events: none; }
.pin-layer.armed { pointer-events: auto; cursor: crosshair; }
.pin { position: absolute; width: var(--space-5); height: var(--space-5); border-radius: 50%; border: var(--line) solid var(--paper); background: var(--accent); color: var(--paper); font: 600 var(--text-micro)/var(--leading-micro) var(--serif); display: grid; place-items: center; box-shadow: 0 var(--space-1) var(--space-2) oklch(0.25 0.01 80 / 0.25); cursor: pointer; pointer-events: auto; }
.pin.note { background: var(--ink); }
.pin.active { outline: 2px solid var(--accent); outline-offset: 2px; }
.line-layer { position: absolute; inset: 0; pointer-events: none; }
.line-layer.armed { pointer-events: auto; cursor: text; user-select: none; }
.line-box { position: absolute; border-radius: var(--radius-sm); }
.line-layer.armed .line-box:hover { background: var(--accent-soft); }
.line-box.selected { background: var(--accent-soft); box-shadow: inset var(--line) 0 0 var(--accent); }
.line-box.ring { outline: 2px solid var(--accent); outline-offset: 1px; animation: ring 2s var(--ease); }
@keyframes ring { 0% { outline-color: var(--refused); } 40% { outline-color: var(--accent); } 100% { outline-color: transparent; } }
.askbar { border-top: var(--line) solid var(--accent); background: var(--raised); padding: var(--space-3) var(--space-4); display: flex; flex-direction: column; gap: var(--space-2); }
.askbar .row1, .askbar .row2 { display: flex; align-items: center; gap: var(--gutter); min-width: 0; }
.askbar .quote { flex: 1; min-width: 0; font-size: var(--text-micro); line-height: var(--leading-micro); padding: 0 var(--gutter); height: var(--space-5); display: flex; align-items: center; background: var(--surface); border-left: var(--line) solid var(--accent); color: var(--ink-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.askline { flex: 1; display: flex; align-items: center; gap: var(--gutter); border: var(--line) solid var(--accent); border-radius: var(--radius-md); background: var(--paper); padding: 0 var(--gutter); height: var(--space-6); }
.askline input { flex: 1; min-width: 0; border: 0; outline: 0; background: transparent; font-size: var(--text-chrome); }
.stage-foot { display: flex; justify-content: space-between; gap: var(--gutter); font-size: var(--text-micro); color: var(--ink-secondary); }

.tabs { display: flex; gap: var(--space-1); border-bottom: var(--line) solid var(--hairline); }
.tabs button { border: 0; border-bottom: 2px solid transparent; background: transparent; padding: var(--gutter) var(--space-2); font-size: var(--text-chrome); color: var(--ink-secondary); }
.tabs button.active { border-bottom-color: var(--accent); color: var(--accent); }
.panel { display: flex; flex-direction: column; gap: var(--space-3); }
.hint { font-size: var(--text-chrome); color: var(--ink-secondary); line-height: var(--leading-chrome); margin: 0; }
.chips { display: flex; flex-wrap: wrap; gap: var(--space-1); }
.chip { height: var(--space-5); padding: 0 var(--space-2); border: var(--line) solid var(--hairline); border-radius: var(--radius-md); background: var(--paper); font-size: var(--text-micro); color: var(--ink-secondary); }
.chip.active { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }
textarea { width: 100%; border: var(--line) solid var(--hairline); border-radius: var(--radius-md); background: var(--paper); padding: var(--gutter); font-size: var(--text-chrome); line-height: var(--leading-chrome); resize: vertical; }
label.field { display: flex; flex-direction: column; gap: var(--space-1); }
.row { display: flex; align-items: center; gap: var(--gutter); }
.row .spacer { flex: 1; }
.primary { height: var(--row); padding: 0 var(--space-4); border: var(--line) solid var(--accent); border-radius: var(--radius-md); background: var(--accent); color: var(--paper); font-size: var(--text-chrome); }
.primary:hover { filter: brightness(1.08); }
.navbtn { height: var(--space-5); padding: 0 var(--space-2); border: var(--line) solid var(--hairline); border-radius: var(--radius-md); background: var(--paper); font-size: var(--text-micro); color: var(--ink-secondary); }
.navbtn.primary2 { border-color: var(--accent); color: var(--accent); }
.divider { height: var(--line); background: var(--hairline); }
.answer { border: var(--line) solid var(--verified); border-radius: var(--radius-md); background: var(--verified-soft); padding: var(--space-3); display: flex; flex-direction: column; gap: var(--space-2); }
.answer.refused { border-color: var(--refused); background: var(--refused-soft); }
.answer .res { display: flex; align-items: baseline; justify-content: space-between; gap: var(--gutter); }
.answer .res strong { font: 600 var(--text-lead)/var(--leading-lead) var(--serif); color: var(--verified); }
.answer.refused .res strong { color: var(--refused); }
.step { display: grid; grid-template-columns: var(--space-4) 1fr; gap: var(--gutter); font-size: var(--text-chrome); line-height: var(--leading-chrome); }
.step .n { color: var(--verified); font-size: var(--text-micro); }
.answer.refused .step .n { color: var(--refused); }
.answer-card { border: var(--line) solid var(--accent); border-radius: var(--radius-md); background: var(--accent-soft); padding: var(--space-3); display: flex; flex-direction: column; gap: var(--space-2); }
.answer-card .head { display: flex; align-items: center; justify-content: space-between; gap: var(--gutter); }
.answer-card .head .label { font-size: var(--text-micro); letter-spacing: 0.06em; text-transform: uppercase; color: var(--accent); }
.answer-card .a { font-size: var(--text-chrome); line-height: var(--leading-chrome); }
.answer-card .src { font-size: var(--text-micro); color: var(--ink-secondary); }
.answer-card .acts { display: flex; gap: var(--space-1); }
.player { border: var(--line) solid var(--verified); border-radius: var(--radius-md); background: var(--verified-soft); padding: var(--space-3); display: flex; flex-direction: column; gap: var(--space-2); }
.player .head { display: flex; align-items: baseline; justify-content: space-between; gap: var(--gutter); }
.player .head .label { font-size: var(--text-micro); letter-spacing: 0.06em; text-transform: uppercase; color: var(--verified); }
.player .title { font: 600 var(--text-chrome)/var(--leading-chrome) var(--serif); }
.player .count { font: 600 var(--text-display)/var(--leading-display) var(--serif); color: var(--verified); }
.player .count small { font: 400 var(--text-chrome)/var(--leading-chrome) -apple-system, sans-serif; color: var(--ink-secondary); }
.player .claim { font: 600 var(--text-body)/var(--leading-body) var(--serif); }
.player .check { font-size: var(--text-chrome); line-height: var(--leading-chrome); color: var(--ink-secondary); }
.player .check .tool { font-size: var(--text-micro); border: var(--line) solid var(--hairline); border-radius: var(--radius-sm); padding: 0 var(--space-1); color: var(--ink-secondary); }
.dots { display: flex; gap: var(--space-1); }
.dots i { flex: 1; height: 3px; background: var(--hairline); border-radius: 1px; }
.dots i.done { background: var(--verified); }
.dots i.now { background: var(--accent); }
.steps-list { display: flex; flex-direction: column; gap: var(--space-1); }
.steps-list button { display: grid; grid-template-columns: var(--space-4) 1fr auto; gap: var(--gutter); align-items: center; min-height: var(--space-6); padding: 0 var(--gutter); border: var(--line) solid transparent; border-radius: var(--radius-md); background: transparent; text-align: left; font-size: var(--text-chrome); line-height: var(--leading-chrome); }
.steps-list button:hover { background: var(--surface); }
.steps-list button.current { background: var(--accent-soft); border-color: var(--accent); }
.steps-list .n { font-size: var(--text-micro); color: var(--ink-secondary); }
.steps-list .s { font-size: var(--text-micro); color: var(--verified); }
.steps-list button.current .s { color: var(--accent); }

.deck { display: flex; flex-direction: column; gap: var(--gutter); }
.card { display: grid; grid-template-columns: 1fr auto; gap: var(--gutter); align-items: baseline; padding: var(--gutter); border: var(--line) solid var(--hairline); border-radius: var(--radius-md); background: var(--raised); text-align: left; }
.card:hover { border-color: var(--accent); }
.card.active { border-color: var(--accent); background: var(--accent-soft); }
.card .lab { font-size: var(--text-micro); letter-spacing: 0.05em; text-transform: uppercase; color: var(--ink-secondary); }
.card .name { font-size: var(--text-chrome); line-height: var(--leading-chrome); }
.card .meta { font-size: var(--text-micro); color: var(--ink-secondary); white-space: nowrap; }
.card.refused { border-color: var(--refused); background: var(--refused-soft); }
.card.refused .meta { color: var(--refused); }
.card .why { grid-column: 1 / -1; font-size: var(--text-micro); color: var(--refused); line-height: var(--leading-micro); }
.build { display: flex; flex-direction: column; gap: var(--space-1); padding-top: var(--space-2); border-top: var(--line) solid var(--hairline); }
.build .bar { height: 3px; background: var(--hairline); border-radius: 1px; overflow: hidden; }
.build .bar i { display: block; height: 100%; background: var(--accent); }
.build .meta { display: flex; justify-content: space-between; font-size: var(--text-micro); color: var(--ink-secondary); }

.spot-list { display: flex; flex-direction: column; gap: var(--space-1); border-top: var(--line) solid var(--hairline); padding-top: var(--space-2); }
.spot-row { display: flex; align-items: center; gap: var(--gutter); min-height: var(--row); padding: 0 var(--gutter); border: var(--line) solid transparent; border-radius: var(--radius-md); background: transparent; text-align: left; font-size: var(--text-chrome); }
.spot-row:hover { background: var(--surface); }
.spot-row.active { border-color: var(--accent); background: var(--accent-soft); }
.spot-row .dot { width: var(--space-4); height: var(--space-4); border-radius: 50%; background: var(--accent); color: var(--paper); display: grid; place-items: center; font-size: var(--text-micro); flex-shrink: 0; }
.spot-row .txt { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.empty { border: var(--line) dashed var(--hairline); border-radius: var(--radius-md); padding: var(--space-4); text-align: center; font-size: var(--text-chrome); color: var(--ink-secondary); }
.prompt { font-family: "SF Mono", ui-monospace, Menlo, monospace; font-size: var(--text-micro); line-height: var(--leading-chrome); white-space: pre-wrap; background: var(--surface); border: var(--line) solid var(--hairline); border-radius: var(--radius-md); padding: var(--space-2); margin: 0; max-height: 200px; overflow: auto; }
.stats { display: grid; grid-template-columns: repeat(2, 1fr); gap: var(--space-1); }
.stat { border: var(--line) solid var(--hairline); border-radius: var(--radius-md); padding: var(--gutter); display: flex; flex-direction: column; gap: var(--space-1); }
.stat b { font: 600 var(--text-lead)/var(--leading-lead) var(--serif); }
.stat span { font-size: var(--text-micro); color: var(--ink-secondary); letter-spacing: 0.04em; text-transform: uppercase; }
.toast { position: fixed; bottom: var(--space-4); left: 50%; transform: translateX(-50%); background: var(--ink); color: var(--paper); border-radius: var(--radius-md); padding: var(--gutter) var(--space-3); font-size: var(--text-chrome); opacity: 0; transition: opacity var(--dur) var(--ease); pointer-events: none; z-index: var(--z-toast); }
.toast.show { opacity: 1; }
:global([data-theme="dark"]) .page-frame { box-shadow: 0 var(--space-2) var(--space-5) oklch(0 0 0 / 0.4); }

@media (max-width: 1180px) {
  .shell { grid-template-columns: 240px minmax(0, 1fr); }
  .state { grid-column: 1 / -1; border-top: var(--line) solid var(--hairline); }
  .book-title { max-width: 180px; }
}
@media (max-width: 760px) {
  .topbar { height: auto; min-height: var(--space-7); flex-wrap: wrap; padding: var(--space-2) var(--space-3); }
  .locate { order: 10; max-width: none; flex-basis: 100%; }
  .shell { grid-template-columns: minmax(0, 1fr); }
  .rail { order: 2; }
}
</style>
