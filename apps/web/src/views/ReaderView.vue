<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute } from "vue-router";
import type {
  Annotation,
  BookListItem,
  BookMeta,
  BookPage,
  LearnerContext,
  LearnerState,
  Problem,
  Prompt,
  SearchHit,
  SolveResponse,
} from "contracts";
import { api } from "../api.ts";
import { flushEvents, session, theme, track } from "../session.ts";

type ShelfState = "loading" | "empty" | "content" | "error";
type Tab = "study" | "tutor" | "progress";
type StudyMode = "read" | "study" | "drill";
type Kind = "equation" | "diff" | "integrate" | "ode";

const studyModes: { id: StudyMode; label: string }[] = [
  { id: "read", label: "Read" },
  { id: "study", label: "Study" },
  { id: "drill", label: "Drill" },
];
const tabs: { id: Tab; label: string }[] = [
  { id: "study", label: "Study" },
  { id: "tutor", label: "Tutor" },
  { id: "progress", label: "Progress" },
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
const hits = ref<SearchHit[]>([]);
const searching = ref(false);
const searchRefCount = ref(0);
const didSearch = ref(false);

const study = ref<StudyMode>("read");
const tab = ref<Tab>("study");
const zoom = ref(1);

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

const pageSpots = computed(() =>
  annotations.value.filter((spot) => spot.page === page.value),
);
const activeSpot = computed(
  () => annotations.value.find((spot) => spot.id === activeSpotId.value) ?? null,
);
const sectionNumber = computed(() => pageData.value?.section_number ?? null);
const activePrompt = computed(
  () => prompts.value.find((item) => item.id === promptId.value) ?? prompts.value[0] ?? null,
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

function toast(message: string): void {
  toastText.value = message;
  if (toastTimer !== undefined) clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => (toastText.value = ""), 1400);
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
  const [spots, state, packet] = await Promise.all([
    api.annotations(session.value, bookId.value ?? undefined),
    api.learnerState(session.value),
    api.learnerContext(session.value),
  ]);
  annotations.value = spots.items;
  learnerState.value = state;
  learnerContext.value = packet;
}

async function loadBooks(): Promise<void> {
  shelf.value = "loading";
  try {
    const result = await api.books();
    books.value = result.items;
    bookId.value = result.default ?? result.items[0]?.id ?? null;
    shelf.value = result.items.length ? "content" : "empty";
    const linked = Number(route.query.page);
    if (Number.isInteger(linked) && linked >= 1) page.value = linked;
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
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Book unavailable";
  }
}

async function loadPage(): Promise<void> {
  if (!bookId.value) return;
  error.value = null;
  imageFailed.value = false;
  pageLoading.value = true;
  try {
    pageData.value = await api.bookPage(page.value, bookId.value);
    track({
      verb: "page_view",
      page: page.value,
      section: pageData.value.section ?? undefined,
      object: bookId.value,
    });
    await refreshLearner();
  } catch (cause) {
    pageData.value = null;
    error.value = cause instanceof Error ? cause.message : "Page unavailable";
  } finally {
    pageLoading.value = false;
  }
}

async function go(delta: number): Promise<void> {
  if (!meta.value) return;
  jump(page.value + delta);
}

function jump(target: number): void {
  if (!meta.value) return;
  const next = Math.min(Math.max(Math.round(target) || 1, 1), meta.value.page_count);
  if (next === page.value) return;
  page.value = next;
  void loadPage();
}

function onPageInput(event: Event): void {
  jump(Number((event.target as HTMLInputElement).value));
}

async function search(): Promise<void> {
  didSearch.value = true;
  if (query.value.trim().length < 2) {
    hits.value = [];
    searchRefCount.value = 0;
    return;
  }
  searching.value = true;
  try {
    const result = await api.bookSearch(query.value, bookId.value ?? undefined);
    hits.value = result.items;
    searchRefCount.value = result.items.length;
    track({
      verb: "search",
      page: page.value,
      payload: { query: query.value, hits: result.items.length },
    });
    await flushEvents();
  } catch {
    hits.value = [];
    searchRefCount.value = 0;
  } finally {
    searching.value = false;
  }
}

async function importPdf(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (!file) return;
  importing.value = true;
  error.value = null;
  try {
    await api.importBook(file);
    page.value = 1;
    await loadBooks();
    toast("Book imported");
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Import failed";
  } finally {
    importing.value = false;
    input.value = "";
  }
}

function setZoom(value: number): void {
  zoom.value = Math.min(2, Math.max(0.5, Math.round(value * 4) / 4));
}

function setStudy(value: StudyMode): void {
  study.value = value;
  track({ verb: "mode", page: page.value, payload: { study: value } });
}

function trackSpot(event: EventItemLike, id: string): void {
  track({ ...event, object: id });
}

type EventItemLike = Parameters<typeof track>[0];

async function pinSpot(event: MouseEvent): Promise<void> {
  if (study.value !== "study") return;
  if ((event.target as HTMLElement).closest(".pin")) return;
  const box = frame.value?.getBoundingClientRect();
  if (!box || !box.width || !box.height) return;
  const id = `spot-${Date.now().toString(36)}`;
  const x = (event.clientX - box.left) / box.width;
  const y = (event.clientY - box.top) / box.height;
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
      },
    },
    id,
  );
  await refreshLearner();
  selectSpot(id);
  toast("Spot pinned");
}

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

async function solve(): Promise<void> {
  const problem = problemText.value.trim();
  if (!problem) return;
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
  } catch (cause) {
    solveError.value = cause instanceof Error ? cause.message : "Solver unavailable";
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
  const target = event.target as HTMLElement;
  const typing = target.tagName === "INPUT" || target.tagName === "TEXTAREA";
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

watch(bookId, () => {
  page.value = 1;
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
  if (toastTimer !== undefined) clearTimeout(toastTimer);
});
</script>

<template>
  <div class="reader">
    <header class="topbar">
      <div class="brand">math<span>·</span>step</div>
      <div class="book-title">{{ meta?.title ?? "Reader" }}</div>
      <span class="badge">{{ meta ? "Demo" : "—" }}</span>
      <label class="search">
        <input
          ref="searchRef"
          v-model="query"
          name="book-search"
          type="search"
          placeholder="Search pages"
          aria-label="Search book"
          @keydown.enter="search"
        />
        <kbd>/</kbd>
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
      <div class="pager">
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
      <div class="zoom">
        <button type="button" class="iconbtn" aria-label="Zoom out" @click="setZoom(zoom - 0.25)">−</button>
        <span class="zoom-label mono">{{ Math.round(zoom * 100) }}%</span>
        <button type="button" class="iconbtn" aria-label="Zoom in" @click="setZoom(zoom + 0.25)">+</button>
      </div>
      <button
        type="button"
        class="iconbtn"
        aria-label="Toggle theme"
        title="Toggle theme"
        @click="theme = theme === 'dark' ? 'light' : 'dark'"
      >
        ◐
      </button>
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
            <div v-for="book in books" :key="book.id" class="book-card">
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
                  @click="bookId = book.id"
                >
                  Open
                </button>
              </div>
            </div>
          </template>
          <label class="ghost import">
            {{ importing ? "Importing" : "＋ Import PDF" }}
            <input name="pdf" type="file" accept="application/pdf" :disabled="importing" @change="importPdf" />
          </label>
        </section>

        <section class="block">
          <div class="block-head">
            <span class="micro">Contents</span>
            <span class="count mono">{{ meta?.toc.length ?? 0 }}</span>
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
              <span class="p mono">{{ entry.start }}</span>
            </button>
          </nav>
        </section>

        <section class="block">
          <div class="block-head">
            <span class="micro">Find</span>
            <span class="count mono">{{ searchRefCount }}</span>
          </div>
          <div v-if="!didSearch" class="message">Enter a term and press Return</div>
          <div v-else-if="searching" class="message">Searching</div>
          <div v-else-if="!hits.length" class="message">No matches</div>
          <div v-else class="results">
            <button
              v-for="hit in hits"
              :key="hit.page"
              type="button"
              class="hit"
              @click="jump(hit.page)"
            >
              <span class="micro mono">p{{ hit.page }} · {{ hit.section ?? "—" }}</span>
              <span class="snip">
                <template v-for="(part, index) in snippetParts(hit.snippet)" :key="index">
                  <mark v-if="part.hit">{{ part.text }}</mark>
                  <template v-else>{{ part.text }}</template>
                </template>
              </span>
            </button>
          </div>
        </section>
      </aside>

      <main class="work">
        <div class="stage-head">
          <span class="section-title">{{ pageData?.section ?? "Reader" }}</span>
          <span class="folio mono">p {{ page }} / {{ meta?.page_count ?? 0 }}</span>
        </div>

        <div v-if="error" class="message error">{{ error }}</div>
        <div v-else-if="pageLoading" class="message">Loading page</div>
        <div v-else-if="!pageData" class="message">Page unavailable</div>
        <div v-else class="page-frame">
          <div class="page-zoom" :style="{ transform: `scale(${zoom})` }">
            <img
              v-if="!imageFailed"
              :src="api.pageImage(page, bookId ?? undefined)"
              :alt="`Page ${page}`"
              @error="imageFailed = true"
            />
            <p v-else class="page-text">{{ pageData.text }}</p>
            <div
              ref="frame"
              class="pin-layer"
              :class="{ armed: study === 'study' }"
              :style="{ opacity: study === 'read' ? 0.35 : 1 }"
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
          </div>
        </div>
        <div class="stage-foot">
          <span>Click the page in Study mode to pin a spot</span>
          <span class="mono">local forge · 150 dpi</span>
        </div>
      </main>

      <aside class="state">
        <div class="tabs" role="tablist">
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

        <section v-show="tab === 'study'" class="panel" role="tabpanel">
          <div class="block-head">
            <span class="micro">Section problems</span>
            <span class="count mono">{{ sectionProblems.length }}</span>
          </div>
          <div v-if="!sectionProblems.length" class="message">
            No authored problems for this section
          </div>
          <div v-else class="chips">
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
            <button v-if="activeSpot" type="button" class="ghost" @click="deleteSpot">Delete</button>
          </div>
          <label class="field">
            <span class="micro">Note</span>
            <textarea v-model="noteText" name="note" rows="2" @change="saveNote"></textarea>
          </label>
          <label class="field">
            <span class="micro">Problem</span>
            <textarea v-model="problemText" name="problem" rows="3"></textarea>
          </label>
          <div class="chips">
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
            <div class="chips">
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
          <div v-else-if="answer" class="answer" :class="{ refused: answer.badge === 'refused' }">
            <div class="res">
              <strong>{{ answer.answer ?? answer.reason ?? "No answer" }}</strong>
              <span class="micro mono">{{ answer.step_count }} steps · {{ answer.badge }}</span>
            </div>
            <div v-for="step in answer.steps" :key="step.index" class="step">
              <span class="n mono">{{ step.index }}</span>
              <span>{{ step.claim }} — {{ step.check }}</span>
            </div>
            <p v-if="answer.badge === 'refused'" class="hint">{{ answer.reason }}</p>
          </div>
          <p v-else class="hint">
            A full verified answer appears here. Click the page in Study mode to pin a problem or a note.
          </p>

          <div class="spot-list">
            <div class="block-head">
              <span class="micro">
                {{ pageSpots.length }} spots · {{ pageSpots.filter((spot) => spot.note).length }} notes
              </span>
              <button type="button" class="ghost" @click="copy(notesText, 'Notes copied', 'copy_notes')">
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

        <section v-show="tab === 'tutor'" class="panel" role="tabpanel">
          <div class="micro">Prompt mode</div>
          <div v-if="!prompts.length" class="message">Prompt registry unavailable</div>
          <div v-else class="chips">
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
            type="button"
            class="primary"
            @click="copy(promptText, 'Prompt + answer copied', 'copy_prompt')"
          >
            Copy prompt + answer
          </button>
        </section>

        <section v-show="tab === 'progress'" class="panel" role="tabpanel">
          <div class="micro">Session packet</div>
          <div class="stats">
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
          <div class="block-head">
            <span class="micro">Needs another pass</span>
            <span class="count mono">{{ learnerState?.weak_pages.length ?? 0 }}</span>
          </div>
          <div v-if="!learnerState?.weak_pages.length" class="message">No weak pages yet</div>
          <div v-else class="chips">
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
            type="button"
            class="ghost"
            @click="copy(learnerContext?.text ?? '', 'Packet copied', 'copy_prompt')"
          >
            Copy packet
          </button>
        </section>
      </aside>
    </div>

    <div class="toast" :class="{ show: toastText }">{{ toastText }}</div>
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
.brand { font: 600 var(--text-chrome)/var(--leading-chrome) var(--serif); letter-spacing: 0.02em; white-space: nowrap; }
.brand span { color: var(--accent); }
.book-title { font-size: var(--text-chrome); color: var(--ink-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 260px; }
.badge { font-size: var(--text-micro); letter-spacing: 0.06em; text-transform: uppercase; color: var(--accent); border: var(--line) solid var(--accent); border-radius: var(--radius-sm); padding: 0 var(--space-1); height: var(--space-3); display: inline-flex; align-items: center; }
.search { flex: 1; max-width: 280px; height: var(--row); display: flex; align-items: center; gap: var(--gutter); border: var(--line) solid var(--hairline); border-radius: var(--radius-md); background: var(--paper); padding: 0 var(--gutter); }
.search input { flex: 1; min-width: 0; border: 0; outline: 0; background: transparent; font-size: var(--text-chrome); }
.search kbd { font-size: var(--text-micro); color: var(--ink-secondary); border: var(--line) solid var(--hairline); border-radius: var(--radius-sm); padding: 0 var(--space-1); }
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
.toc button .p { font-size: var(--text-micro); color: var(--ink-secondary); }
.toc button[data-level="2"] .t { padding-left: var(--space-3); }
.toc button[data-level="3"] .t { padding-left: var(--space-5); color: var(--ink-secondary); }

.results { display: flex; flex-direction: column; gap: var(--space-1); }
.hit { display: flex; flex-direction: column; gap: var(--space-1); width: 100%; padding: var(--gutter); border: var(--line) solid transparent; border-radius: var(--radius-md); background: transparent; text-align: left; }
.hit:hover { background: var(--surface); border-color: var(--hairline); }
.hit .snip { font-size: var(--text-chrome); color: var(--ink-secondary); line-height: var(--leading-chrome); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.hit mark { background: var(--accent-soft); color: var(--accent); }

.work { min-width: 0; display: flex; flex-direction: column; gap: var(--gutter); }
.stage-head { display: flex; align-items: baseline; justify-content: space-between; gap: var(--gutter); min-height: var(--row); }
.section-title { font: 600 var(--text-lead)/var(--leading-lead) var(--serif); }
.folio { font-size: var(--text-micro); color: var(--ink-secondary); }
.page-frame { position: relative; margin: 0 auto; width: min(100%, 560px); border: var(--line) solid var(--hairline); border-radius: var(--radius-sm); background: var(--raised); box-shadow: 0 var(--space-2) var(--space-5) oklch(0.25 0.01 80 / 0.1); overflow: hidden; }
.page-zoom { transform-origin: top left; transition: transform var(--dur) var(--ease); }
.page-frame img { display: block; width: 100%; height: auto; }
.page-text { margin: 0; padding: var(--space-4); white-space: pre-wrap; font-size: var(--text-body); line-height: 1.7; }
.pin-layer { position: absolute; inset: 0; pointer-events: none; }
.pin-layer.armed { pointer-events: auto; cursor: crosshair; }
.pin { position: absolute; width: var(--space-5); height: var(--space-5); border-radius: 50%; border: var(--line) solid var(--paper); background: var(--accent); color: var(--paper); font: 600 var(--text-micro)/var(--leading-micro) var(--serif); display: grid; place-items: center; box-shadow: 0 var(--space-1) var(--space-2) oklch(0.25 0.01 80 / 0.25); cursor: pointer; }
.pin.note { background: var(--ink); }
.pin.active { outline: 2px solid var(--accent); outline-offset: 2px; }
.stage-foot { display: flex; justify-content: space-between; gap: var(--gutter); font-size: var(--text-micro); color: var(--ink-secondary); }

.tabs { display: flex; gap: var(--space-1); border-bottom: var(--line) solid var(--hairline); }
.tabs button { border: 0; border-bottom: 2px solid transparent; background: transparent; padding: var(--gutter) var(--space-2); font-size: var(--text-chrome); color: var(--ink-secondary); }
.tabs button.active { border-bottom-color: var(--accent); color: var(--accent); }
.panel { display: flex; flex-direction: column; gap: var(--space-3); }
.panel[style*="display: none"] { display: none; }
.hint { font-size: var(--text-chrome); color: var(--ink-secondary); line-height: var(--leading-chrome); margin: 0; }
.chips { display: flex; flex-wrap: wrap; gap: var(--space-1); }
.chip { height: var(--space-5); padding: 0 var(--space-2); border: var(--line) solid var(--hairline); border-radius: var(--radius-md); background: var(--paper); font-size: var(--text-micro); color: var(--ink-secondary); }
.chip.active { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }
textarea { width: 100%; border: var(--line) solid var(--hairline); border-radius: var(--radius-md); background: var(--paper); padding: var(--gutter); font-size: var(--text-chrome); line-height: var(--leading-chrome); resize: vertical; }
label.field { display: flex; flex-direction: column; gap: var(--space-1); }
.row { display: flex; align-items: center; gap: var(--gutter); }
.primary { height: var(--row); padding: 0 var(--space-4); border: var(--line) solid var(--accent); border-radius: var(--radius-md); background: var(--accent); color: var(--paper); font-size: var(--text-chrome); }
.primary:hover { filter: brightness(1.08); }
.answer { border: var(--line) solid var(--verified); border-radius: var(--radius-md); background: var(--verified-soft); padding: var(--space-3); display: flex; flex-direction: column; gap: var(--space-2); }
.answer.refused { border-color: var(--refused); background: var(--refused-soft); }
.answer .res { display: flex; align-items: baseline; justify-content: space-between; gap: var(--gutter); }
.answer .res strong { font: 600 var(--text-lead)/var(--leading-lead) var(--serif); color: var(--verified); }
.answer.refused .res strong { color: var(--refused); }
.step { display: grid; grid-template-columns: var(--space-4) 1fr; gap: var(--gutter); font-size: var(--text-chrome); line-height: var(--leading-chrome); }
.step .n { color: var(--verified); font-size: var(--text-micro); }
.answer.refused .step .n { color: var(--refused); }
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
  .search { order: 10; max-width: none; flex-basis: 100%; }
  .shell { grid-template-columns: minmax(0, 1fr); }
  .rail { order: 2; }
}
</style>
