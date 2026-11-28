<script setup lang="ts">
import type { Problem } from "contracts";

const props = defineProps<{
  problem: Problem | null;
  problems: Problem[];
}>();

const emit = defineEmits<{ select: [id: string] }>();

function title(id: string): string {
  return props.problems.find((item) => item.id === id)?.topic ?? id;
}
</script>

<template>
  <section v-if="props.problem" v-feature="'solver-problem-path'" class="chain">
    <div class="micro">Problem path</div>
    <div class="row">
      <button
        v-for="id in props.problem.requires"
        :key="id"
        type="button"
        class="chip"
        @click="emit('select', id)"
      >
        ← {{ title(id) }}
      </button>
      <span class="chip current">{{ props.problem.topic }}</span>
      <button
        v-for="id in props.problem.next"
        :key="id"
        type="button"
        class="chip"
        @click="emit('select', id)"
      >
        {{ title(id) }} →
      </button>
    </div>
  </section>
</template>

<style scoped>
.chain {
  display: flex;
  flex-direction: column;
  gap: var(--gutter);
}

.row {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1);
}

.chip {
  height: var(--row);
  padding: 0 var(--gutter);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--paper);
  color: var(--ink);
  font-size: var(--text-chrome);
}

button.chip:hover {
  border-color: var(--accent);
}

.current {
  background: var(--accent);
  border-color: var(--accent);
  color: var(--paper);
  font-weight: 600;
}
</style>
