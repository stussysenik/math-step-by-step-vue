<script setup lang="ts">
import { RouterLink, RouterView } from "vue-router";
import { resetSession, session, theme } from "./session.ts";
import { track } from "./session.ts";

const tabs = [
  { to: "/solve", label: "Solver" },
  { to: "/reader", label: "Reader" },
  { to: "/library", label: "Library" },
  { to: "/study", label: "Study" },
];

function onReset(): void {
  resetSession();
  track({ verb: "mode", payload: { action: "session reset" } });
}
</script>

<template>
  <div class="shell">
    <header class="topbar">
      <div class="brand">
        <span class="mark">∫</span>
        <span>math-step-by-step</span>
      </div>
      <nav class="tabs" aria-label="Sections">
        <RouterLink
          v-for="tab in tabs"
          :key="tab.to"
          :to="tab.to"
          class="tab"
          active-class="tab-active"
        >
          {{ tab.label }}
        </RouterLink>
      </nav>
      <div class="tools">
        <button
          class="chip"
          type="button"
          :title="`Session ${session}`"
          @click="onReset"
        >
          Session {{ session.slice(0, 8) }}
        </button>
        <button
          class="chip"
          type="button"
          :aria-label="`Theme ${theme}`"
          @click="theme = theme === 'light' ? 'dark' : 'light'"
        >
          {{ theme === 'light' ? 'Light' : 'Dark' }}
        </button>
      </div>
    </header>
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
}

.topbar {
  display: flex;
  align-items: center;
  gap: 24px;
  height: 40px;
  padding: 0 12px;
  border-bottom: 1px solid var(--hairline);
  background: var(--bg);
  flex: none;
}

.brand {
  display: flex;
  align-items: center;
  gap: var(--gutter);
  font-size: var(--chrome);
  font-weight: 600;
  white-space: nowrap;
}

.mark {
  display: grid;
  place-items: center;
  width: 20px;
  height: 20px;
  border-radius: var(--radius);
  background: var(--accent-soft);
  color: var(--accent);
  font-size: 14px;
}

.tabs {
  display: flex;
  gap: 2px;
  flex: 1;
}

.tab {
  display: inline-flex;
  align-items: center;
  height: var(--row);
  padding: 0 10px;
  border-radius: var(--radius);
  color: var(--secondary);
  font-size: var(--chrome);
  text-decoration: none;
}

.tab:hover {
  background: var(--surface);
  color: var(--label);
}

.tab-active {
  background: var(--surface);
  color: var(--label);
  font-weight: 600;
}

.tools {
  display: flex;
  gap: var(--gutter);
}

.chip {
  height: var(--row);
  padding: 0 8px;
  border: 1px solid var(--hairline);
  border-radius: var(--radius);
  background: var(--bg);
  color: var(--secondary);
  font-size: var(--micro);
}

.chip:hover {
  border-color: var(--accent);
  color: var(--label);
}

.view {
  flex: 1;
  min-height: 0;
  overflow: auto;
}
</style>
