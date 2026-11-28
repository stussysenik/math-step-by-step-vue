<script setup lang="ts">
import type { Problem } from "contracts";

export type LibraryState = "loading" | "error" | "empty" | "content";

const props = defineProps<{
  state: LibraryState;
  problems: Problem[];
  activeId: string | null;
}>();

const emit = defineEmits<{
  select: [id: string];
  retry: [];
}>();
</script>

<template>
  <section v-feature="'solver-problem-library'" class="library">
    <div class="head">
      <span class="micro">Corpus</span>
      <span class="mono count">{{ props.problems.length }}</span>
    </div>

    <div v-if="props.state === 'loading'" v-feature="'solver-empty-states'" class="message">Loading corpus</div>
    <div v-else-if="props.state === 'error'" v-feature="'solver-empty-states'" class="message">
      <span>Corpus unavailable</span>
      <button type="button" class="retry" @click="emit('retry')">Retry</button>
    </div>
    <div v-else-if="props.state === 'empty'" v-feature="'solver-empty-states'" class="message">No problems yet</div>
    <div v-else class="list">
      <button
        v-for="item in props.problems"
        :key="item.id"
        type="button"
        class="card"
        :class="{ active: item.id === props.activeId }"
        @click="emit('select', item.id)"
      >
        <span class="topic micro">{{ item.topic }}</span>
        <span class="statement mono">{{ item.statement }}</span>
      </button>
    </div>
  </section>
</template>

<style scoped>
.library {
  display: flex;
  flex-direction: column;
  gap: var(--gutter);
  min-height: 0;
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
  align-items: center;
  gap: var(--gutter);
  font-size: var(--text-chrome);
  color: var(--ink-secondary);
  padding: var(--gutter) 0;
}

.retry {
  height: var(--row);
  padding: 0 var(--space-2);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--paper);
  color: var(--ink);
  font-size: var(--text-micro);
}

.list {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  overflow: auto;
  min-height: 0;
}

.card {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  width: 100%;
  text-align: left;
  padding: var(--gutter);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--paper);
}

.card:hover {
  border-color: var(--accent);
}

.card.active {
  background: var(--accent-soft);
  border-color: var(--accent);
}

.topic {
  color: var(--ink-secondary);
}

.statement {
  font-size: var(--text-chrome);
  color: var(--ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
