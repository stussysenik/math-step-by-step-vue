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
  <section class="library">
    <div class="head">
      <span class="micro">Corpus</span>
      <span class="mono count">{{ props.problems.length }}</span>
    </div>

    <div v-if="props.state === 'loading'" class="message">Loading corpus</div>
    <div v-else-if="props.state === 'error'" class="message">
      <span>Corpus unavailable</span>
      <button type="button" class="retry" @click="emit('retry')">Retry</button>
    </div>
    <div v-else-if="props.state === 'empty'" class="message">No problems yet</div>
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
  font-size: var(--micro);
  color: var(--secondary);
}

.message {
  display: flex;
  align-items: center;
  gap: var(--gutter);
  font-size: var(--chrome);
  color: var(--secondary);
  padding: var(--gutter) 0;
}

.retry {
  height: var(--row);
  padding: 0 8px;
  border: 1px solid var(--hairline);
  border-radius: var(--radius);
  background: var(--bg);
  color: var(--label);
  font-size: var(--micro);
}

.list {
  display: flex;
  flex-direction: column;
  gap: 4px;
  overflow: auto;
  min-height: 0;
}

.card {
  display: flex;
  flex-direction: column;
  gap: 2px;
  width: 100%;
  text-align: left;
  padding: var(--gutter);
  border: 1px solid var(--hairline);
  border-radius: var(--radius);
  background: var(--bg);
}

.card:hover {
  border-color: var(--accent);
}

.card.active {
  background: var(--accent-soft);
  border-color: var(--accent);
}

.topic {
  color: var(--secondary);
}

.statement {
  font-size: var(--chrome);
  color: var(--label);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
