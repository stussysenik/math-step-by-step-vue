<script setup lang="ts">
import type { SolveResponse } from "contracts";

const props = defineProps<{
  busy: boolean;
  error: string | null;
  result: SolveResponse | null;
}>();
</script>

<template>
  <section class="answer" aria-live="polite">
    <div v-if="props.busy" class="state">
      <span class="spinner" aria-hidden="true" />
      <span>Verifying</span>
    </div>

    <div v-else-if="props.error" class="state error">
      <span class="badge refused">unavailable</span>
      <span>{{ props.error }}</span>
    </div>

    <div v-else-if="props.result" class="body">
      <div class="summary">
        <span
          class="badge"
          :class="props.result.badge === 'verified' ? 'verified' : 'refused'"
        >
          {{ props.result.badge }}
        </span>
        <span class="mono count">{{ props.result.step_count }} steps</span>
        <span class="mono count">{{ props.result.mode }}</span>
      </div>

      <p v-if="props.result.badge === 'refused'" class="reason">
        {{ props.result.reason ?? "No verified step" }}
      </p>

      <template v-else>
        <div class="final mono">{{ props.result.answer }}</div>
        <ol class="timeline">
          <li v-for="step in props.result.steps" :key="step.index" class="step">
            <span class="rail">
              <span class="dot mono">{{ step.index }}</span>
              <span v-if="step.index < props.result.step_count" class="line" />
            </span>
            <span class="detail">
              <span class="claim">{{ step.claim }}</span>
              <code class="check mono">{{ step.check }}</code>
              <span class="tool micro">{{ step.tool }}</span>
            </span>
          </li>
        </ol>
      </template>
    </div>

    <div v-else class="state muted">No answer</div>
  </section>
</template>

<style scoped>
.answer {
  border: 1px solid var(--hairline);
  border-radius: var(--radius);
  background: var(--surface);
  padding: 12px;
  min-height: 96px;
}

.state {
  display: flex;
  align-items: center;
  gap: var(--gutter);
  font-size: var(--body);
  color: var(--secondary);
}

.state.error {
  color: var(--danger);
}

.muted {
  color: var(--secondary);
}

.spinner {
  width: 12px;
  height: 12px;
  border: 2px solid var(--hairline);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.summary {
  display: flex;
  align-items: center;
  gap: var(--gutter);
  margin-bottom: 12px;
}

.badge {
  font-size: var(--micro);
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  padding: 2px 6px;
  border-radius: 2px;
}

.badge.verified {
  color: var(--good);
  background: var(--good-soft);
}

.badge.refused {
  color: var(--danger);
  background: var(--danger-soft);
}

.count {
  font-size: var(--micro);
  color: var(--secondary);
}

.final {
  font-size: 24px;
  font-weight: 600;
  margin-bottom: 12px;
}

.reason {
  margin: 0;
  font-size: var(--body);
  color: var(--secondary);
}

.timeline {
  list-style: none;
  margin: 0;
  padding: 0;
}

.step {
  display: flex;
  gap: var(--gutter);
}

.rail {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 22px;
  flex: none;
}

.dot {
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  border: 1px solid var(--accent);
  border-radius: 50%;
  color: var(--accent);
  font-size: var(--micro);
  background: var(--bg);
  flex: none;
}

.line {
  width: 1px;
  flex: 1;
  min-height: 8px;
  background: var(--hairline);
}

.detail {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding-bottom: 12px;
  min-width: 0;
}

.claim {
  font-size: var(--body);
}

.check {
  font-size: var(--chrome);
  color: var(--secondary);
  white-space: pre-wrap;
  word-break: break-word;
}

.tool {
  font-size: var(--micro);
}
</style>
