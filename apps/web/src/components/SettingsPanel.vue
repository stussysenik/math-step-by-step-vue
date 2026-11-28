<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue";
import {
  FEATURE_GROUPS,
  ALL_FEATURES,
  enabled,
  hiddenSurfaces,
  moveSurface,
  resetAll,
  showSurface,
  surfaceOrder,
  toggle,
  type SurfaceId,
} from "../features.ts";
import { theme } from "../session.ts";

const emit = defineEmits<{ close: [] }>();

const filter = ref("");
const filterRef = ref<HTMLInputElement | null>(null);
const dragging = ref<SurfaceId | null>(null);
const labels: Record<SurfaceId, string> = {
  solve: "Solver", reader: "Reader", library: "Library", study: "Study",
};

const groups = computed(() =>
  FEATURE_GROUPS.map((section) => ({
    title: section.title,
    items: section.items.filter((item) =>
      item.label.toLowerCase().includes(filter.value.trim().toLowerCase())),
  })).filter((section) => section.items.length > 0),
);

const activeCount = computed(() => ALL_FEATURES.filter((item) => enabled(item.id)).length);

const visibleCount = computed(() =>
  surfaceOrder.value.filter((id) => !hiddenSurfaces.value.includes(id)).length);

function restore(): void {
  resetAll();
  filter.value = "";
}

function close(): void {
  emit("close");
}

function drop(id: SurfaceId): void {
  if (!dragging.value || dragging.value === id) return;
  moveSurface(dragging.value, surfaceOrder.value.indexOf(id) - surfaceOrder.value.indexOf(dragging.value));
  dragging.value = null;
}

function move(id: SurfaceId, event: KeyboardEvent): void {
  const delta = event.key === "ArrowUp" ? -1 : event.key === "ArrowDown" ? 1 : 0;
  if (!delta) return;
  event.preventDefault();
  moveSurface(id, delta);
  nextTick(() => {
    const index = surfaceOrder.value.indexOf(id);
    document.querySelectorAll<HTMLButtonElement>(".grip")[index]?.focus();
  });
}

onMounted(() => filterRef.value?.focus());
</script>

<template>
  <aside class="panel" aria-label="Control board" @keydown.esc="close">
    <div class="panel-head">
      <span class="panel-title">Control board</span>
      <button class="icon-btn" type="button" aria-label="Close control board" @click="close">×</button>
    </div>
    <div class="filter-wrap">
      <input
        ref="filterRef"
        v-model="filter"
        class="filter"
        type="search"
        placeholder="Filter modules"
        aria-label="Filter modules"
      />
      <div class="theme-row">
        <span class="row-name">Theme</span>
        <div class="segment" role="group" aria-label="Theme">
          <button type="button" :aria-pressed="theme === 'light'" @click="theme = 'light'">Light</button>
          <button type="button" :aria-pressed="theme === 'dark'" @click="theme = 'dark'">Dark</button>
        </div>
      </div>
    </div>
    <div class="panel-body">
      <section v-for="section in groups" :key="section.title" class="group">
        <div class="group-head">
          <h2 class="micro group-title">{{ section.title }}</h2>
          <span class="group-count">{{ section.items.filter(item => enabled(item.id)).length }} / {{ section.items.length }}</span>
        </div>
        <template v-if="section.title === 'Workspace'">
          <div class="col-head"><span class="micro">Surface</span><span class="micro">Show</span></div>
          <ul class="surfaces">
            <li
              v-for="id in surfaceOrder"
              :key="id"
              class="surface-row"
              :class="{ off: hiddenSurfaces.includes(id) }"
              draggable="true"
              @dragstart="dragging = id"
              @dragend="dragging = null"
              @dragover.prevent
              @drop.prevent="drop(id)"
            >
              <button
                class="grip"
                type="button"
                :aria-label="`Move ${labels[id]}`"
                title="Drag to reorder · arrow keys to move"
                @keydown="move(id, $event)"
              >⠿</button>
              <span class="surface-name">{{ labels[id] }}</span>
              <input
                type="checkbox"
                :checked="!hiddenSurfaces.includes(id)"
                :disabled="visibleCount === 1 && !hiddenSurfaces.includes(id)"
                :aria-label="`Show ${labels[id]}`"
                @change="showSurface(id, ($event.target as HTMLInputElement).checked)"
              />
            </li>
          </ul>
        </template>
        <div v-for="item in section.items" :key="item.id" class="row" :class="{ off: !enabled(item.id) }">
          <span class="row-name">{{ item.label }}</span>
          <button
            class="switch"
            type="button"
            :aria-pressed="enabled(item.id)"
            :aria-label="item.label"
            :disabled="item.locked"
            :title="item.locked ? 'Invariant — cannot be switched off' : undefined"
            @click="toggle(item.id)"
          >{{ enabled(item.id) ? "On" : "Off" }}</button>
        </div>
      </section>
    </div>
    <div class="panel-foot">
      <span class="total">{{ activeCount }} / {{ ALL_FEATURES.length }} on</span>
      <div class="tools">
        <button class="link-btn" type="button" @click="restore">Restore defaults</button>
        <button class="primary" type="button" @click="close">Done</button>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.panel {
  position: fixed;
  top: 56px;
  right: 0;
  z-index: var(--z-dropdown);
  display: flex;
  flex-direction: column;
  width: min(360px, calc(100vw - 2 * var(--space-3)));
  height: calc(100vh - 56px);
  background: var(--surface);
  border-left: var(--line) solid var(--hairline);
}
.panel-head,
.panel-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex: none;
  padding: 0 var(--space-4);
}
.panel-head { height: 40px; border-bottom: var(--line) solid var(--hairline); }
.panel-foot { height: 48px; border-top: var(--line) solid var(--hairline); }
.panel-title { font-size: var(--text-body); font-weight: 600; }
.icon-btn {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border-radius: var(--radius-sm);
  color: var(--ink-tertiary);
  font-size: 16px;
}
.icon-btn:hover { background: var(--accent-soft); color: var(--ink); }
.filter-wrap { flex: none; padding: var(--space-2) var(--space-4); border-bottom: var(--line) solid var(--hairline); }
.filter {
  width: 100%;
  height: var(--space-7);
  padding: 0 var(--space-2);
  border: var(--line) solid var(--hairline);
  border-radius: var(--radius-sm);
  background: var(--paper);
  font-size: var(--text-chrome);
}
.theme-row { display: flex; align-items: center; justify-content: space-between; margin-top: var(--space-2); }
.segment { display: inline-flex; border: var(--line) solid var(--hairline); border-radius: var(--radius-sm); overflow: hidden; }
.segment button {
  padding: var(--space-1) var(--space-2);
  border-right: var(--line) solid var(--hairline);
  color: var(--ink-secondary);
  font-size: var(--text-chrome);
}
.segment button:last-child { border-right: 0; }
.segment button[aria-pressed="true"] { background: var(--accent-soft); color: var(--accent); font-weight: 500; }
.panel-body { flex: 1; min-height: 0; overflow: auto; padding: 0 var(--space-4); }
.group { padding: var(--space-3) 0 var(--space-2); border-bottom: var(--line) solid var(--hairline); }
.group:last-child { border-bottom: 0; }
.group-head { display: flex; align-items: baseline; justify-content: space-between; margin-bottom: var(--space-1); }
.group-title { margin: 0; font: inherit; }
.group-count, .total { font-family: "SF Mono", ui-monospace, Menlo, monospace; font-size: var(--text-micro); color: var(--ink-tertiary); }
.row, .surface-row { display: flex; align-items: center; gap: var(--space-2); min-height: 24px; }
.row { padding: var(--space-1) 0; }
.surface-row { min-height: var(--row); }
.row-name, .surface-name { flex: 1; font-size: var(--text-chrome); }
.row.off .row-name, .surface-row.off .surface-name { color: var(--ink-tertiary); }
.switch {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 20px;
  border: var(--line) solid var(--hairline);
  border-radius: var(--radius-sm);
  color: var(--ink-secondary);
  font-size: var(--text-micro);
  font-weight: 500;
}
.switch[aria-pressed="true"] { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }
.col-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 24px;
  padding-left: var(--space-7);
  border-bottom: var(--line) solid var(--hairline);
}
.surfaces { list-style: none; margin: 0; padding: 0; }
.grip {
  display: grid;
  place-items: center;
  flex: none;
  width: 20px;
  height: var(--row);
  color: var(--ink-tertiary);
  font-size: 14px;
  cursor: grab;
}
.surface-row input { width: 16px; height: 16px; margin: 0; accent-color: var(--accent); }
.link-btn { padding: var(--space-1) var(--space-2); border-radius: var(--radius-sm); color: var(--ink-secondary); font-size: var(--text-chrome); }
.link-btn:hover { background: var(--accent-soft); color: var(--ink); }
.primary {
  height: 28px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  background: var(--accent);
  color: var(--paper-light);
  font-size: var(--text-chrome);
  font-weight: 500;
}
.tools { display: flex; align-items: center; gap: var(--space-1); }
@media (pointer: coarse) {
  .switch { min-height: var(--touch); }
  .grip { min-height: var(--touch); }
}
</style>
