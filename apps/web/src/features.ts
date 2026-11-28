import { computed, ref, watch } from "vue";
import type { Directive } from "vue";

export type SurfaceId = "solve" | "reader" | "library" | "study";

const SURFACES: SurfaceId[] = ["solve", "reader", "library", "study"];

const slug = (value: string): string =>
  value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

const group = (title: string, items: string[], locked: string[] = []) => ({
  title,
  items: items.map((label) => ({
    id: `${slug(title)}-${slug(label)}`,
    label,
    locked: locked.includes(label),
  })),
});

export const FEATURE_GROUPS = [
  group("Workspace", ["Surface tabs", "Brand", "Theme tool", "Session id", "Safe-area insets", "Touch targets", "Reduced motion", "Keyboard shortcuts"]),
  group("Solver", ["Problem path", "Problem library", "Editor", "Ctrl+Enter", "Modes", "Solve", "Busy state", "Badge + count", "Step timeline", "Refusal reason", "Show all steps", "Check answer", "Empty states", "State rail", "Provenance"]),
  group("Reader page", ["Book identity", "Shelf + switch", "Import PDF", "Pager", "Deep link", "Zoom", "Contents", "Coverage meters", "Page image", "Text fallback", "Line drag", "Line highlight", "Spot pinning", "Read dimming", "Locate", "Find rail", "Transcript", "Show on page", "Provenance trace"]),
  group("Reader ask", ["Ask composer", "Quote", "Intent chips", "Explain hits", "Refusal card", "Prompt selection", "Problem kinds", "Solve modes"]),
  group("Reader panels", ["Panel tabs", "Study panel", "Section problems", "Note editor", "Delete spot", "Spot list", "Copy notes", "Step player", "Show all steps", "Deck examples", "Build book", "Tutor copy", "Progress stats", "Weak pages", "Copy packet", "Toasts"]),
  group("Library", ["Text filter", "Topic filter", "Problem rows", "Concept tags", "Source + license", "State rail", "Corpus states"]),
  group("Study", ["Review", "Reset session", "Copy context", "Copy notes", "Metrics", "Weak pages", "Annotations", "State rail", "Next page"]),
  group("Chrome & text", ["Micro labels", "Stage heading", "Expression", "Helper hint", "Counts", "Monospace values", "Toasts"]),
  group("Data", ["Usage events", "Learner state", "Annotations sync", "Transcript parse"]),
  group("Invariants", ["Focus ring", "Honest states", "One primary action"], ["Focus ring", "Honest states", "One primary action"]),
];

export const ALL_FEATURES = FEATURE_GROUPS.flatMap((section) => section.items);

const KEY = "mss.features";
const validIds = new Set(ALL_FEATURES.map((feature) => feature.id));

interface Stored {
  flags?: unknown;
  order?: unknown;
  hidden?: unknown;
}

function load(): Stored {
  try {
    const parsed: unknown = JSON.parse(localStorage.getItem(KEY) ?? "{}");
    return parsed && typeof parsed === "object" ? (parsed as Stored) : {};
  } catch {
    return {};
  }
}

function loadFlags(saved: Stored): Record<string, boolean> {
  const flags: Record<string, boolean> = {};
  if (saved.flags && typeof saved.flags === "object") {
    for (const [id, value] of Object.entries(saved.flags)) {
      if (validIds.has(id) && typeof value === "boolean") flags[id] = value;
    }
  }
  return flags;
}

function loadOrder(saved: Stored): SurfaceId[] {
  const order = saved.order;
  if (!Array.isArray(order) || order.length !== SURFACES.length) return [...SURFACES];
  if (new Set(order).size !== SURFACES.length) return [...SURFACES];
  if (!order.every((id) => SURFACES.includes(id as SurfaceId))) return [...SURFACES];
  return order as SurfaceId[];
}

function loadHidden(saved: Stored): SurfaceId[] {
  const hidden = saved.hidden;
  if (!Array.isArray(hidden)) return [];
  const ids = hidden.filter((id): id is SurfaceId => SURFACES.includes(id as SurfaceId));
  return [...new Set(ids)].slice(0, SURFACES.length - 1);
}

const saved = load();
export const flags = ref<Record<string, boolean>>(loadFlags(saved));
export const surfaceOrder = ref<SurfaceId[]>(loadOrder(saved));
export const hiddenSurfaces = ref<SurfaceId[]>(loadHidden(saved));

export const visibleSurfaces = computed(() =>
  surfaceOrder.value.filter((id) => !hiddenSurfaces.value.includes(id)),
);

export function enabled(id: string): boolean {
  const feature = ALL_FEATURES.find((item) => item.id === id);
  if (feature?.locked) return true;
  return flags.value[id] !== false;
}

export function toggle(id: string): void {
  const feature = ALL_FEATURES.find((item) => item.id === id);
  if (!feature || feature.locked) return;
  flags.value[id] = !enabled(id);
}

export function showSurface(id: SurfaceId, show: boolean): void {
  const next = show
    ? hiddenSurfaces.value.filter((item) => item !== id)
    : [...hiddenSurfaces.value.filter((item) => item !== id), id];
  if (next.length >= SURFACES.length) return;
  hiddenSurfaces.value = next;
}

export function moveSurface(id: SurfaceId, delta: number): void {
  const from = surfaceOrder.value.indexOf(id);
  const to = from + delta;
  if (from < 0 || to < 0 || to >= surfaceOrder.value.length) return;
  const order = [...surfaceOrder.value];
  order.splice(from, 1);
  order.splice(to, 0, id);
  surfaceOrder.value = order;
}

export function resetAll(): void {
  flags.value = {};
  surfaceOrder.value = [...SURFACES];
  hiddenSurfaces.value = [];
}

watch(
  [flags, surfaceOrder, hiddenSurfaces],
  () => {
    localStorage.setItem(KEY, JSON.stringify({
      flags: flags.value,
      order: surfaceOrder.value,
      hidden: hiddenSurfaces.value,
    }));
  },
  { deep: true },
);

const listeners = new Map<HTMLElement, () => void>();

/** v-feature="'solver-editor'" hides the element when the flag is off. */
export const feature: Directive<HTMLElement, string> = {
  mounted(el, binding) {
    const apply = () => {
      el.hidden = !enabled(binding.value);
    };
    listeners.set(el, apply);
    apply();
  },
  updated(el, binding) {
    const apply = listeners.get(el);
    if (apply) apply();
  },
  unmounted(el) {
    listeners.delete(el);
  },
};

watch(
  flags,
  () => {
    for (const apply of listeners.values()) apply();
    document.documentElement.dataset.motion = enabled("workspace-reduced-motion") ? "reduce" : "full";
    document.documentElement.dataset.safeArea = enabled("workspace-safe-area-insets") ? "on" : "off";
    document.documentElement.dataset.touch = enabled("workspace-touch-targets") ? "on" : "off";
    document.documentElement.dataset.disabled = ALL_FEATURES
      .filter((item) => !enabled(item.id))
      .map((item) => item.id)
      .join(" ");
  },
  { deep: true, immediate: true },
);
