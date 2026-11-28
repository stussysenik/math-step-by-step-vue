<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import type { Annotation, LearnerContext, LearnerState } from "contracts";
import { api } from "../api.ts";
import { enabled } from "../features.ts";
import { resetSession, session, track } from "../session.ts";

type LoadState = "loading" | "ready" | "error";

const router = useRouter();
const load = ref<LoadState>("loading");
const state = ref<LearnerState | null>(null);
const context = ref<LearnerContext | null>(null);
const annotations = ref<Annotation[]>([]);
const error = ref<string | null>(null);
const copied = ref<string | null>(null);

const accuracy = computed(() => {
  const checks = state.value?.checks;
  if (!checks?.total) return null;
  return `${checks.correct}/${checks.total}`;
});

const minutes = computed(() =>
  Math.floor((state.value?.study_seconds ?? 0) / 60),
);

async function loadAll(): Promise<void> {
  load.value = "loading";
  error.value = null;
  try {
    const [nextContext, nextAnnotations] = await Promise.all([
      enabled("data-learner-state") ? api.learnerContext(session.value) : Promise.resolve(null),
      api.annotations(session.value),
    ]);
    context.value = nextContext;
    state.value = nextContext?.state ?? null;
    annotations.value = nextAnnotations.items;
    load.value = "ready";
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Learner data unavailable";
    load.value = "error";
  }
}

async function copy(text: string, label: string): Promise<void> {
  if (label === "Context" && !enabled("study-copy-context")) return;
  if (label === "Notes" && !enabled("study-copy-notes")) return;
  try {
    await navigator.clipboard.writeText(text);
    copied.value = label;
    track({ verb: label === "Context" ? "copy_prompt" : "copy_notes" });
    window.setTimeout(() => {
      copied.value = null;
    }, 1200);
  } catch {
    copied.value = "Clipboard unavailable";
  }
}

function openPage(page: number | null): void {
  if (page === null) return;
  track({ verb: "toc_jump", page, section: "Study" });
  void router.push({ path: "/reader", query: { page: String(page) } });
}

function review(): void {
  if (enabled("study-review")) void loadAll();
}

function onReset(): void {
  if (!enabled("study-reset-session")) return;
  resetSession();
  void loadAll();
}

function openNext(): void {
  if (enabled("study-next-page")) openPage(state.value?.next_page ?? null);
}

onMounted(() => {
  void loadAll();
  track({ verb: "page_view", section: "Study" });
});
</script>

<template>
  <div class="study">
    <aside class="controls">
      <section class="block">
        <div class="micro">Session</div>
        <div class="mono value">{{ session }}</div>
        <button v-feature="'study-review'" type="button" class="action primary" @click="review">Review</button>
        <button v-feature="'study-reset-session'" type="button" class="action" @click="onReset">Reset session</button>
      </section>

      <section class="block">
        <div class="micro">Export</div>
        <button
          v-feature="'study-copy-context'"
          type="button"
          class="action"
          :disabled="!context?.text"
          @click="copy(context?.text ?? '', 'Context')"
        >
          {{ copied === "Context" ? "Copied" : "Copy context" }}
        </button>
        <button
          v-feature="'study-copy-notes'"
          type="button"
          class="action"
          :disabled="!annotations.length"
          @click="copy(annotations.map((a) => a.note).filter(Boolean).join('\n\n'), 'Notes')"
        >
          {{ copied === "Notes" ? "Copied" : "Copy notes" }}
        </button>
      </section>

      <section class="block">
        <div class="micro">Notes</div>
        <div class="mono count">{{ annotations.length }}</div>
      </section>
    </aside>

    <section class="work">
      <div class="head">
        <span class="micro">Learner context</span>
        <span class="micro">{{ copied }}</span>
      </div>

      <div v-if="load === 'loading'" class="message">Loading learner</div>
      <div v-else-if="load === 'error'" class="message error">
        <span>{{ error }}</span>
        <button type="button" class="retry" @click="loadAll">Retry</button>
      </div>

      <template v-else-if="state">
        <article class="context mono">
          <pre>{{ context?.text }}</pre>
        </article>

        <section v-feature="'study-metrics'" class="metrics">
          <div class="metric">
            <span class="micro">Pages</span>
            <span class="mono number">{{ state.pages_visited }}</span>
          </div>
          <div class="metric">
            <span class="micro">Time</span>
            <span class="mono number">{{ minutes }}m</span>
          </div>
          <div class="metric">
            <span class="micro">Solves</span>
            <span class="mono number">
              {{ state.solves.verified }}/{{ state.solves.verified + state.solves.refused }}
            </span>
          </div>
          <div class="metric">
            <span class="micro">Own answers</span>
            <span class="mono number">{{ accuracy ?? "—" }}</span>
          </div>
          <div class="metric">
            <span class="micro">Reveals</span>
            <span class="mono number">{{ state.reveals }}</span>
          </div>
          <div class="metric">
            <span class="micro">Spots</span>
            <span class="mono number">{{ state.spots }}</span>
          </div>
        </section>

        <section v-feature="'study-weak-pages'" class="group">
          <div class="head">
            <span class="micro">Weak pages</span>
            <span class="mono count">{{ state.weak_pages.length }}</span>
          </div>
          <div v-if="!state.weak_pages.length" class="message">None recorded</div>
          <div v-else class="list">
            <button
              v-for="item in state.weak_pages"
              :key="item.page"
              type="button"
              class="row"
              @click="openPage(item.page)"
            >
              <span class="mono page">p{{ item.page }}</span>
              <span class="section">{{ item.section ?? "—" }}</span>
              <span class="reason micro">{{ item.reason }}</span>
              <span class="arrow micro">Open →</span>
            </button>
          </div>
        </section>

        <section v-feature="'study-annotations'" class="group">
          <div class="head">
            <span class="micro">Annotations</span>
            <span class="mono count">{{ annotations.length }}</span>
          </div>
          <div v-if="!annotations.length" class="message">No annotations</div>
          <div v-else class="list">
            <div v-for="item in annotations" :key="item.id" class="annotation">
              <button type="button" class="row" @click="openPage(item.page)">
                <span class="mono page">{{ item.page === null ? "—" : `p${item.page}` }}</span>
                <span class="section">{{ item.section ?? item.kind }}</span>
                <span
                  v-if="item.result"
                  class="badge"
                  :class="item.result.badge === 'verified' ? 'good' : 'bad'"
                >
                  {{ item.result.badge ?? "none" }}
                </span>
              </button>
              <p v-if="item.note" class="note">{{ item.note }}</p>
              <code v-if="item.problem" class="problem mono">{{ item.problem }}</code>
            </div>
          </div>
        </section>
      </template>
      <div v-else class="message">Learner state off</div>
    </section>

    <aside v-feature="'study-state-rail'" class="state">
      <div class="block">
        <div class="micro">Subject</div>
        <div class="value">{{ state?.subject ?? "—" }}</div>
      </div>
      <div class="block">
        <div class="micro">Last page</div>
        <div class="value mono">{{ state?.last_page ?? "—" }}</div>
        <div class="small">{{ state?.last_section ?? "—" }}</div>
      </div>
      <div class="block">
        <div class="micro">Next page</div>
        <button
          v-feature="'study-next-page'"
          type="button"
          class="action"
          :disabled="state?.next_page === null || state?.next_page === undefined"
          @click="openNext"
        >
          {{ state?.next_page ?? "—" }}
        </button>
      </div>
      <div class="block">
        <div class="micro">Checks</div>
        <div class="value mono">
          {{ state?.checks.correct ?? 0 }}/{{ state?.checks.total ?? 0 }}
        </div>
      </div>
      <div class="block">
        <div class="micro">Notes</div>
        <div class="value mono">{{ state?.notes ?? 0 }}</div>
      </div>
      <footer class="footer micro">SymPy · local · free</footer>
    </aside>
  </div>
</template>

<style scoped>
.study {
  display: grid;
  grid-template-columns: var(--rail) minmax(0, 1fr) var(--state);
  gap: var(--space-4);
  max-width: 1440px;
  margin: 0 auto;
  padding: var(--space-4);
  align-items: start;
}

.controls {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.block {
  display: flex;
  flex-direction: column;
  gap: var(--gutter);
  min-width: 0;
}

.action,
.retry {
  height: var(--row);
  padding: 0 var(--gutter);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--paper);
  color: var(--ink);
  font-size: var(--text-chrome);
  text-align: left;
}

.action:hover,
.retry:hover {
  border-color: var(--accent);
}

.action.primary {
  background: var(--accent);
  border-color: var(--accent);
  color: var(--paper);
  font-weight: 500;
}

.action.primary:hover {
  filter: brightness(1.08);
}

.action:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.value {
  font-size: var(--text-body);
}

.small {
  font-size: var(--text-chrome);
  color: var(--ink-secondary);
}

.count {
  font-size: var(--text-micro);
  color: var(--ink-secondary);
}

.work {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  min-width: 0;
}

.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--gutter);
}

.message {
  font-size: var(--text-chrome);
  color: var(--ink-secondary);
}

.message.error {
  color: var(--refused);
}

.context {
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--surface);
  padding: var(--space-3);
  margin: 0;
  overflow: auto;
}

.context pre {
  margin: 0;
  font: inherit;
  font-size: var(--text-chrome);
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.metrics {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-1);
  background: var(--hairline);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.metric {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--gutter);
  background: var(--paper);
}

.number {
  font-size: 18px;
  font-weight: 600;
}

.group {
  display: flex;
  flex-direction: column;
  gap: var(--gutter);
}

.list {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.row {
  display: grid;
  grid-template-columns: 48px minmax(0, 1fr) auto auto;
  align-items: center;
  gap: var(--gutter);
  width: 100%;
  min-height: var(--row);
  padding: var(--space-1) var(--gutter);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--paper);
  color: var(--ink);
  font-size: var(--text-chrome);
  text-align: left;
}

.row:hover {
  border-color: var(--accent);
}

.page {
  color: var(--accent);
}

.section {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.reason {
  color: var(--ink-secondary);
}

.arrow {
  color: var(--accent);
}

.annotation {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.badge {
  font-size: var(--text-micro);
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

.badge.good {
  color: var(--verified);
}

.badge.bad {
  color: var(--refused);
}

.note {
  margin: 0;
  font-size: var(--text-chrome);
  color: var(--ink-secondary);
  white-space: pre-wrap;
}

.problem {
  font-size: var(--text-chrome);
  color: var(--ink-secondary);
  white-space: pre-wrap;
  word-break: break-word;
}

.state {
  display: flex;
  flex-direction: column;
  gap: var(--gutter);
  border-left: 1px solid var(--hairline);
  padding-left: var(--space-3);
}

.footer {
  margin-top: var(--space-2);
  text-align: right;
}

@media (max-width: 1080px) {
  .study {
    grid-template-columns: 240px minmax(0, 1fr);
  }

  .state {
    grid-column: 1 / -1;
    border-left: 0;
    border-top: 1px solid var(--hairline);
    padding-left: 0;
    flex-direction: row;
    flex-wrap: wrap;
    gap: var(--space-4);
  }
}

@media (max-width: 720px) {
  .study {
    grid-template-columns: minmax(0, 1fr);
  }

  .controls {
    order: 2;
  }

  .metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
