<script setup lang="ts">
import { RouterLink, RouterView } from "vue-router";
import { theme } from "./session.ts";

const tabs = [
  { to: "/solve", label: "Solver" },
  { to: "/reader", label: "Reader" },
  { to: "/library", label: "Library" },
  { to: "/study", label: "Study" },
];
</script>

<template>
  <div class="shell">
    <header class="top">
      <span class="brand">math-step-by-step</span>
      <button
        class="tool"
        type="button"
        :aria-label="`Theme ${theme}`"
        @click="theme = theme === 'light' ? 'dark' : 'light'"
      >
        {{ theme === 'light' ? 'Light' : 'Dark' }}
      </button>
    </header>
    <nav class="surfaces" aria-label="Surfaces">
      <RouterLink
        v-for="tab in tabs"
        :key="tab.to"
        :to="tab.to"
        class="surface"
        active-class="surface-active"
      >
        {{ tab.label }}
      </RouterLink>
    </nav>
    <main class="view">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
.shell {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding-left: env(safe-area-inset-left);
  padding-right: env(safe-area-inset-right);
}

.top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex: none;
  padding: calc(var(--space-4) + env(safe-area-inset-top)) var(--space-6) var(--space-4);
  border-bottom: 1px solid var(--hairline);
  background: var(--paper);
}

.brand {
  font-size: var(--text-body);
  font-weight: 600;
  letter-spacing: -0.01em;
}

.tool {
  background: none;
  border: 0;
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  color: var(--ink-secondary);
  font-size: var(--text-chrome);
}

.tool:hover {
  background: var(--accent-soft);
  color: var(--ink);
}

.surfaces {
  display: flex;
  gap: var(--space-8);
  flex: none;
  padding: 0 var(--space-6);
  border-bottom: 1px solid var(--hairline);
  background: var(--paper);
}

.surface {
  display: inline-flex;
  align-items: center;
  height: var(--row);
  border-bottom: 2px solid transparent;
  color: var(--ink-tertiary);
  font-size: var(--text-chrome);
  text-decoration: none;
}

.surface:hover {
  color: var(--ink);
}

.surface-active {
  border-bottom-color: var(--accent);
  color: var(--ink);
  font-weight: 500;
}

.view {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding-bottom: env(safe-area-inset-bottom);
}

@media (max-width: 480px) {
  .surfaces {
    gap: var(--space-3);
    padding: 0 var(--space-4);
  }
}

@media (pointer: coarse) {
  .tool {
    min-height: var(--touch);
  }

  .surface {
    min-width: var(--touch);
  }
}
</style>
