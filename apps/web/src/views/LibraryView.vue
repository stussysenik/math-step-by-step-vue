<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import type { Problem } from "contracts";
import { api } from "../api.ts";
import { enabled } from "../features.ts";
import { track } from "../session.ts";

const router = useRouter();
const problems = ref<Problem[]>([]);
const state = ref<"loading" | "error" | "empty" | "content">("loading");
const query = ref("");
const topic = ref<string | null>(null);

const topics = computed(() =>
  [...new Set(problems.value.map((p) => p.topic))].sort(),
);

const filtered = computed(() => {
  const needle = enabled("library-text-filter") ? query.value.trim().toLowerCase() : "";
  return problems.value.filter((p) => {
    if (enabled("library-topic-filter") && topic.value && p.topic !== topic.value) return false;
    if (!needle) return true;
    return (
      p.topic.toLowerCase().includes(needle) ||
      p.statement.toLowerCase().includes(needle) ||
      p.concepts.some((c) => c.toLowerCase().includes(needle))
    );
  });
});

async function load(): Promise<void> {
  state.value = "loading";
  try {
    problems.value = await api.problems();
    state.value = problems.value.length ? "content" : "empty";
  } catch {
    state.value = "error";
  }
}

function open(item: Problem): void {
  track({ verb: "toc_jump", section: item.topic, object: item.id });
  void router.push({ path: "/solve", query: { problem: item.id } });
}

onMounted(() => {
  void load();
  track({ verb: "page_view", section: "Library" });
});
</script>

<template>
  <div class="library-view">
    <aside class="controls">
      <section class="block">
        <div class="micro">Filter</div>
        <input
          v-feature="'library-text-filter'"
          v-model="query"
          class="input mono"
          type="search"
          placeholder="topic, term, concept"
          aria-label="Filter problems"
        />
      </section>
      <section class="block">
        <div class="micro">Topics</div>
        <div v-feature="'library-topic-filter'" class="list">
          <button
            type="button"
            class="item"
            :class="{ active: topic === null }"
            @click="topic = null"
          >
            <span>All</span>
            <span class="mono small">{{ problems.length }}</span>
          </button>
          <button
            v-for="name in topics"
            :key="name"
            type="button"
            class="item"
            :class="{ active: topic === name }"
            @click="topic = name"
          >
            <span>{{ name }}</span>
            <span class="mono small">
              {{ problems.filter((p) => p.topic === name).length }}
            </span>
          </button>
        </div>
      </section>
    </aside>

    <section class="work">
      <div class="head">
        <span class="micro">Problems</span>
        <span class="mono count">{{ filtered.length }}</span>
      </div>

      <div v-feature="'library-corpus-states'" v-if="state === 'loading'" class="message">Loading corpus</div>
      <div v-feature="'library-corpus-states'" v-else-if="state === 'error'" class="message">
        <span>Corpus unavailable</span>
        <button v-feature="'library-corpus-states'" type="button" class="retry" @click="load">Retry</button>
      </div>
      <div v-feature="'library-corpus-states'" v-else-if="state === 'empty'" class="message">No problems yet</div>
      <div v-feature="'library-corpus-states'" v-else-if="!filtered.length" class="message">No matches</div>
      <div v-else class="table">
        <button
          v-feature="'library-problem-rows'"
          v-for="item in filtered"
          :key="item.id"
          type="button"
          class="row"
          @click="open(item)"
        >
          <span class="topic">{{ item.topic }}</span>
          <span class="statement mono">{{ item.statement }}</span>
          <span v-feature="'library-concept-tags'" class="concepts">
            <span v-for="concept in item.concepts" :key="concept" class="tag">{{ concept }}</span>
          </span>
          <span v-feature="'library-source-license'" class="source micro">{{ item.source.kind }} · {{ item.source.license }}</span>
        </button>
      </div>
    </section>

    <aside v-feature="'library-state-rail'" class="state">
      <div class="block">
        <div class="micro">Shown</div>
        <div class="value mono">{{ filtered.length }}</div>
      </div>
      <div class="block">
        <div class="micro">Corpus</div>
        <div class="value mono">{{ problems.length }}</div>
      </div>
      <div class="block">
        <div class="micro">Topic</div>
        <div class="value">{{ topic ?? "All" }}</div>
      </div>
      <footer class="footer micro">SymPy · local · free</footer>
    </aside>
  </div>
</template>

<style scoped>
.library-view {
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
}

.input {
  width: 100%;
  height: var(--row);
  padding: 0 var(--gutter);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--paper);
  font-size: var(--text-chrome);
}

.list {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  max-height: 320px;
  overflow: auto;
}

.item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: var(--row);
  padding: var(--space-1) var(--gutter);
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  background: transparent;
  color: var(--ink);
  font-size: var(--text-chrome);
}

.item:hover {
  background: var(--surface);
}

.item.active {
  background: var(--accent-soft);
  border-color: var(--accent);
  color: var(--accent);
}

.small {
  font-size: var(--text-micro);
  color: var(--ink-secondary);
}

.work {
  display: flex;
  flex-direction: column;
  gap: var(--gutter);
  min-width: 0;
}

.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.count {
  font-size: var(--text-micro);
  color: var(--ink-secondary);
}

.message {
  display: flex;
  gap: var(--gutter);
  align-items: center;
  font-size: var(--text-chrome);
  color: var(--ink-secondary);
}

.retry {
  height: var(--row);
  padding: 0 var(--gutter);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--paper);
  font-size: var(--text-chrome);
}

.table {
  display: flex;
  flex-direction: column;
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.row {
  display: grid;
  grid-template-columns: 110px minmax(0, 1fr) 140px 90px 50px;
  align-items: center;
  gap: var(--gutter);
  min-height: 32px;
  padding: var(--gutter);
  border: 0;
  border-bottom: 1px solid var(--hairline);
  background: var(--paper);
  text-align: left;
}

.row:last-child {
  border-bottom: 0;
}

.row:hover {
  background: var(--surface);
}

.topic {
  font-size: var(--text-chrome);
  color: var(--ink);
}

.statement {
  font-size: var(--text-chrome);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.concepts {
  display: flex;
  gap: var(--space-1);
  overflow: hidden;
}

.tag {
  font-size: var(--text-micro);
  padding: var(--space-1) var(--space-1);
  border: 1px solid var(--hairline);
  border-radius: 2px;
  color: var(--ink-secondary);
  white-space: nowrap;
}

.source {
  color: var(--ink-secondary);
}

.state {
  display: flex;
  flex-direction: column;
  gap: var(--gutter);
  border-left: 1px solid var(--hairline);
  padding-left: var(--space-3);
}

.value {
  font-size: var(--text-body);
}

.footer {
  margin-top: var(--space-2);
  text-align: right;
}

@media (max-width: 1080px) {
  .library-view {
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

  .row {
    grid-template-columns: 90px minmax(0, 1fr) 50px;
  }

  .concepts,
  .source {
    display: none;
  }
}

@media (max-width: 720px) {
  .library-view {
    grid-template-columns: minmax(0, 1fr);
  }

  .controls {
    order: 2;
  }
}
</style>
