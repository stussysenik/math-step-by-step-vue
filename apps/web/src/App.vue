<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { RouterLink, RouterView, useRoute, useRouter } from "vue-router";
import SettingsPanel from "./components/SettingsPanel.vue";
import { enabled, visibleSurfaces, type SurfaceId } from "./features.ts";
import { theme } from "./session.ts";

const route = useRoute();
const router = useRouter();
const open = ref(false);
const settings = ref<HTMLButtonElement | null>(null);

function close(): void {
  open.value = false;
  nextTick(() => settings.value?.focus());
}

function outside(event: MouseEvent): void {
  if (!open.value) return;
  const target = event.target as HTMLElement;
  if (target.closest(".panel") || target.closest("#settings")) return;
  close();
}

onMounted(() => {
  document.addEventListener("click", outside);
  document.addEventListener("keydown", escape);
});
onBeforeUnmount(() => {
  document.removeEventListener("click", outside);
  document.removeEventListener("keydown", escape);
});

function escape(event: KeyboardEvent): void {
  if (open.value && event.key === "Escape") close();
}

watch(
  () => route.path,
  (path) => {
    const current = path.split("/")[1] as SurfaceId;
    if (!visibleSurfaces.value.includes(current) && visibleSurfaces.value.length) {
      router.replace(`/${visibleSurfaces.value[0]}`);
    }
  },
  { immediate: true },
);

watch(visibleSurfaces, (list) => {
  const current = route.path.split("/")[1] as SurfaceId;
  if (!list.includes(current) && list.length) router.replace(`/${list[0]}`);
});
</script>

<template>
  <div class="shell" :class="{ 'no-safe': !enabled('workspace-safe-area-insets') }">
    <header class="top">
      <span v-feature="'workspace-brand'" class="brand">math-step-by-step</span>
      <div class="tools">
        <button
          v-feature="'workspace-theme-tool'"
          class="tool"
          type="button"
          :aria-label="`Theme ${theme}`"
          @click="theme = theme === 'light' ? 'dark' : 'light'"
        >
          {{ theme === 'light' ? 'Light' : 'Dark' }}
        </button>
        <button
          id="settings"
          ref="settings"
          class="tool"
          type="button"
          aria-controls="settings-panel"
          :aria-expanded="open"
          @click="open = !open"
        >
          <span aria-hidden="true">⚙</span> Settings
        </button>
      </div>
    </header>
    <nav v-feature="'workspace-surface-tabs'" class="surfaces" aria-label="Surfaces">
      <RouterLink
        v-for="id in visibleSurfaces"
        :key="id"
        :to="`/${id}`"
        class="surface"
        active-class="surface-active"
      >
        {{ id === 'solve' ? 'Solver' : id === 'reader' ? 'Reader' : id === 'library' ? 'Library' : 'Study' }}
      </RouterLink>
    </nav>
    <main class="view">
      <RouterView />
    </main>
    <SettingsPanel v-if="open" id="settings-panel" @close="close" />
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

.shell.no-safe {
  padding-left: 0;
  padding-right: 0;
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

.no-safe .top {
  padding-top: var(--space-4);
}

.brand {
  font-size: var(--text-body);
  font-weight: 600;
  letter-spacing: -0.01em;
}

.tools {
  display: flex;
  align-items: center;
  gap: var(--space-1);
}

.tool {
  background: none;
  border: 0;
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  color: var(--ink-secondary);
  font-size: var(--text-chrome);
}

.tool:hover,
.tool[aria-expanded="true"] {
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

.no-safe .view {
  padding-bottom: 0;
}

@media (max-width: 480px) {
  .surfaces {
    gap: var(--space-3);
    padding: 0 var(--space-4);
  }
}

@media (pointer: coarse) {
  :root[data-touch="off"] {
    --row: var(--space-5);
  }

  .tool {
    min-height: var(--touch);
  }

  .surface {
    min-width: var(--touch);
  }
}
</style>
