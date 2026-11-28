<script setup lang="ts">
import type { SolveResponse } from "contracts";
import { enabled } from "../features.ts";

const props = defineProps<{
  busy: boolean;
  error: string | null;
  result: SolveResponse | null;
}>();
</script>

<template>
  <section class="answer" aria-live="polite">
    <div v-if="props.busy" class="state">
      <span v-feature="'solver-busy-state'" class="spinner" aria-hidden="true" />
      <span>Verifying</span>
    </div>

    <div v-else-if="props.error" class="state error">
      <span class="badge refused">unavailable</span>
      <span>{{ props.error }}</span>
    </div>

    <div v-else-if="props.result" class="body">
      <div v-feature="'solver-badge-count'" class="summary">
        <span
          class="badge"
          :class="props.result.badge === 'verified' ? 'verified' : 'refused'"
        >
          {{ props.result.badge }}
        </span>
        <span class="mono count">{{ props.result.step_count }} steps</span>
        <span class="mono count">{{ props.result.mode }}</span>
      </div>

      <p v-if="props.result.badge === 'refused'" v-feature="'solver-refusal-reason'" class="reason">
        {{ props.result.reason ?? "No verified step" }}
      </p>

      <template v-else>
        <div class="final mono">{{ props.result.answer }}</div>
        <ol v-feature="'solver-step-timeline'" class="timeline">
          <li
            v-for="step in enabled('solver-show-all-steps') ? props.result.steps : props.result.steps.slice(0, 1)"
            :key="step.index"
            class="step"
          >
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

    <div v-else v-feature="'solver-empty-states'" class="state muted">No answer</div>
  </section>
</template>

<style scoped>
.answer {
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--surface);
  padding: var(--space-3);
  min-height: 96px;
}

.state {
  display: flex;
  align-items: center;
  gap: var(--gutter);
  font-size: var(--text-body);
  color: var(--ink-secondary);
}

.state.error {
  color: var(--refused);
}

.muted {
  color: var(--ink-secondary);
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
  margin-bottom: var(--space-3);
}

.badge {
  font-size: var(--text-micro);
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  padding: var(--space-1) var(--space-2);
  border-radius: 2px;
}

.badge.verified {
  color: var(--verified);
  background: var(--verified-soft);
}

.badge.refused {
  color: var(--refused);
  background: var(--refused-soft);
}

.count {
  font-size: var(--text-micro);
  color: var(--ink-secondary);
}

.final {
  font-size: 24px;
  font-weight: 600;
  margin-bottom: var(--space-3);
}

.reason {
  margin: 0;
  font-size: var(--text-body);
  color: var(--ink-secondary);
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
  font-size: var(--text-micro);
  background: var(--paper);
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
  gap: var(--space-1);
  padding-bottom: var(--space-3);
  min-width: 0;
}

.claim {
  font-size: var(--text-body);
}

.check {
  font-size: var(--text-chrome);
  color: var(--ink-secondary);
  white-space: pre-wrap;
  word-break: break-word;
}

.tool {
  font-size: var(--text-micro);
}
</style>
