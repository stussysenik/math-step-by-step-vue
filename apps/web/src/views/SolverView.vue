<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import type { CheckResponse, Mode, Problem, SolveResponse } from "contracts";
import { api } from "../api.ts";
import { track } from "../session.ts";
import { enabled } from "../features.ts";
import AnswerPanel from "../components/AnswerPanel.vue";
import ProblemLibrary, { type LibraryState } from "../components/ProblemLibrary.vue";
import DependencyChain from "../components/DependencyChain.vue";

const MODES: Mode[] = ["clearest", "fastest"];

const route = useRoute();
const router = useRouter();

const problems = ref<Problem[]>([]);
const libraryState = ref<LibraryState>("loading");
const activeId = ref<string | null>(null);
const text = ref("");
const mode = ref<Mode>("clearest");
const result = ref<SolveResponse | null>(null);
const error = ref<string | null>(null);
const busy = ref(false);
const studentAnswer = ref("");
const checkResult = ref<CheckResponse | null>(null);
const checking = ref(false);

const active = computed(() => problems.value.find((p) => p.id === activeId.value) ?? null);

async function load(): Promise<void> {
  libraryState.value = "loading";
  try {
    problems.value = await api.problems();
    libraryState.value = problems.value.length ? "content" : "empty";
    const linked = typeof route.query.problem === "string" ? route.query.problem : null;
    activeId.value = linked && problems.value.some((p) => p.id === linked)
      ? linked
      : (problems.value[0]?.id ?? null);
  } catch {
    libraryState.value = "error";
  }
}

async function solve(source: string): Promise<void> {
  if (!enabled("solver-solve")) return;
  const problem = source.trim();
  if (!problem) return;
  busy.value = true;
  error.value = null;
  result.value = null;
  checkResult.value = null;
  try {
    const next = await api.solve(problem, mode.value);
    result.value = next;
    track({
      verb: "solve",
      object: problem,
      section: active.value?.topic,
      payload: {
        problem,
        badge: next.badge,
        step_count: next.step_count,
        answer: next.answer,
        reason: next.reason,
      },
    });
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Engine unavailable";
  } finally {
    busy.value = false;
  }
}

function select(id: string): void {
  activeId.value = id;
  void router.replace({ query: { ...route.query, problem: id } });
}

async function check(): Promise<void> {
  if (!enabled("solver-check-answer")) return;
  const answer = studentAnswer.value.trim();
  if (!answer || !text.value.trim()) return;
  checking.value = true;
  try {
    checkResult.value = await api.check(text.value.trim(), answer, mode.value);
    track({
      verb: "check",
      section: active.value?.topic,
      payload: { correct: checkResult.value.correct, answer },
    });
  } catch (cause) {
    checkResult.value = {
      problem: text.value,
      answer,
      correct: false,
      expected: null,
      reason: cause instanceof Error ? cause.message : "Check unavailable",
      badge: "refused",
    };
  } finally {
    checking.value = false;
  }
}

function onKeydown(event: KeyboardEvent): void {
  if (!enabled("workspace-keyboard-shortcuts")) return;
  if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
    event.preventDefault();
    if (!enabled("solver-ctrl-enter")) return;
    void solve(text.value);
  }
}

watch(activeId, (id) => {
  const selected = problems.value.find((p) => p.id === id);
  if (!selected) return;
  text.value = selected.statement;
  studentAnswer.value = "";
  track({ verb: "page_view", section: selected.topic, object: selected.statement });
  void solve(selected.statement);
});

watch(mode, (value) => {
  track({ verb: "mode", payload: { mode: value } });
  if (text.value.trim()) void solve(text.value);
});

onMounted(() => {
  void load();
  track({ verb: "page_view", section: "Solver" });
});
</script>

<template>
  <div class="solver">
    <aside class="controls">
      <ProblemLibrary
        v-feature="'solver-problem-library'"
        :state="libraryState"
        :problems="problems"
        :active-id="activeId"
        @select="select"
        @retry="load"
      />
      <DependencyChain v-feature="'solver-problem-path'" :problem="active" :problems="problems" @select="select" />
    </aside>

    <section class="work">
      <div v-feature="'solver-editor'" class="editor">
        <div class="head">
          <span class="micro">Problem</span>
          <span v-feature="'solver-ctrl-enter'" class="mono hint">Ctrl+Enter</span>
        </div>
        <textarea
          v-model="text"
          class="input mono"
          rows="3"
          spellcheck="false"
          autocapitalize="off"
          autocomplete="off"
          placeholder="3*x + 5 = 11"
          aria-label="Problem"
          @keydown="onKeydown"
        />
        <div class="row">
          <div v-feature="'solver-modes'" class="modes" role="group" aria-label="Mode">
            <button
              v-for="option in MODES"
              :key="option"
              type="button"
              class="mode"
              :class="{ active: mode === option }"
              :aria-pressed="mode === option"
              @click="mode = option"
            >
              {{ option }}
            </button>
          </div>
          <button
            v-feature="'solver-solve'"
            type="button"
            class="solve"
            :disabled="busy || !text.trim()"
            @click="solve(text)"
          >
            {{ busy && enabled("solver-busy-state") ? "Verifying" : "Solve" }}
          </button>
        </div>
      </div>

      <AnswerPanel :busy="busy" :error="error" :result="result" />
    </section>

    <aside v-feature="'solver-state-rail'" class="state">
      <div class="block">
        <div class="micro">Mode</div>
        <div class="value">{{ mode }}</div>
      </div>
      <div class="block">
        <div class="micro">Steps</div>
        <div class="value mono">{{ result?.step_count ?? 0 }}</div>
      </div>
      <div class="block">
        <div class="micro">Badge</div>
        <div class="value" :class="result?.badge === 'refused' ? 'danger' : ''">
          {{ result?.badge ?? "none" }}
        </div>
      </div>
      <div v-if="active" v-feature="'solver-provenance'" class="block source">
        <div class="micro">Source</div>
        <div class="value small">{{ active.source.kind }} · {{ active.source.license }}</div>
        <div class="tags">
          <span v-for="concept in active.concepts" :key="concept" class="tag">{{ concept }}</span>
        </div>
      </div>

      <div v-feature="'solver-check-answer'" class="block check">
        <div class="micro">Your answer</div>
        <input
          v-model="studentAnswer"
          class="input mono"
          type="text"
          placeholder="2, 3"
          aria-label="Your answer"
          @keydown.enter="check"
        />
        <button type="button" class="check-button" :disabled="checking || !studentAnswer.trim()" @click="check">
          Check
        </button>
        <div v-if="checkResult" class="check-result">
          <span class="badge" :class="checkResult.correct ? 'good' : 'bad'">
            {{ checkResult.correct ? "correct" : "incorrect" }}
          </span>
          <span v-if="checkResult.expected" class="mono">
            expected {{ checkResult.expected }}
          </span>
          <span v-if="checkResult.reason" class="reason">{{ checkResult.reason }}</span>
        </div>
      </div>
    </aside>
  </div>
</template>

<style scoped>
.solver {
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
  min-width: 0;
}

.work {
  display: flex;
  flex-direction: column;
  gap: var(--gutter);
  min-width: 0;
}

.editor {
  display: flex;
  flex-direction: column;
  gap: var(--gutter);
}

.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.hint {
  font-size: var(--text-micro);
  color: var(--ink-secondary);
}

.input {
  width: 100%;
  padding: var(--gutter);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--paper);
  color: var(--ink);
  font-size: var(--text-body);
  resize: vertical;
}

.input:focus {
  border-color: var(--accent);
}

.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--gutter);
}

.modes {
  display: flex;
  gap: var(--space-1);
}

.mode {
  height: var(--row);
  padding: 0 var(--space-3);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--paper);
  color: var(--ink-secondary);
  font-size: var(--text-chrome);
}

.mode.active {
  background: var(--accent-soft);
  border-color: var(--accent);
  color: var(--accent);
  font-weight: 600;
}

.solve {
  height: 28px;
  padding: 0 var(--space-4);
  border: 1px solid var(--accent);
  border-radius: var(--radius-md);
  background: var(--accent);
  color: var(--paper);
  font-size: var(--text-chrome);
  font-weight: 600;
}

.solve:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.state {
  display: flex;
  flex-direction: column;
  gap: var(--gutter);
  border-left: 1px solid var(--hairline);
  padding-left: var(--space-3);
}

.block {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  min-width: 0;
}

.value {
  font-size: var(--text-body);
}

.value.small {
  font-size: var(--text-chrome);
  color: var(--ink-secondary);
}

.danger {
  color: var(--refused);
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1);
  margin-top: var(--space-1);
}

.tag {
  font-size: var(--text-micro);
  padding: var(--space-1) var(--space-1);
  border: 1px solid var(--hairline);
  border-radius: 2px;
  color: var(--ink-secondary);
}

.check {
  margin-top: var(--space-2);
  padding-top: var(--gutter);
  border-top: 1px solid var(--hairline);
}

.check-button {
  margin-top: var(--space-1);
  height: var(--row);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--paper);
  color: var(--ink);
  font-size: var(--text-chrome);
}

.check-button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.check-result {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  font-size: var(--text-chrome);
}

.badge {
  align-self: flex-start;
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

.reason {
  color: var(--ink-secondary);
}

@media (max-width: 1080px) {
  .solver {
    grid-template-columns: 240px minmax(0, 1fr);
  }

  .state {
    grid-column: 1 / -1;
    border-left: 0;
    border-top: 1px solid var(--hairline);
    padding-left: 0;
    padding-top: var(--gutter);
    flex-direction: row;
    flex-wrap: wrap;
    gap: var(--space-4);
  }
}

@media (max-width: 720px) {
  .solver {
    grid-template-columns: minmax(0, 1fr);
  }

  .controls {
    order: 2;
  }
}

@media (pointer: coarse) {
  .solve,
  .input {
    min-height: var(--touch);
  }
}
</style>
