import { ref, watch } from "vue";
import type { EventItem } from "contracts";
import { api } from "./api.ts";

const SESSION_KEY = "mss.session";
const THEME_KEY = "mss.theme";

function loadSession(): string {
  const saved = localStorage.getItem(SESSION_KEY);
  if (saved && saved.length >= 8) return saved;
  const fresh = `s-${crypto.randomUUID().replaceAll("-", "").slice(0, 16)}`;
  localStorage.setItem(SESSION_KEY, fresh);
  return fresh;
}

function loadTheme(): "light" | "dark" {
  const saved = localStorage.getItem(THEME_KEY);
  if (saved === "light" || saved === "dark") return saved;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export const session = ref(loadSession());
export const theme = ref(loadTheme());

watch(
  theme,
  (value) => {
    document.documentElement.dataset.theme = value;
    localStorage.setItem(THEME_KEY, value);
  },
  { immediate: true },
);

let queue: EventItem[] = [];
let timer: number | undefined;
let inflight: Promise<void> = Promise.resolve();

async function send(events: EventItem[]): Promise<void> {
  try {
    await api.events({ session: session.value, events });
  } catch {
    // Event tracking is best-effort; a dropped batch must not break the reader.
  }
}

function dispatch(): void {
  if (!queue.length) return;
  const events = queue;
  queue = [];
  inflight = inflight.then(() => send(events));
}

function flush(): void {
  if (timer !== undefined) {
    clearTimeout(timer);
    timer = undefined;
  }
  dispatch();
}

export function track(event: EventItem): void {
  queue.push(event);
  if (queue.length >= 20) {
    flush();
    return;
  }
  if (timer !== undefined) clearTimeout(timer);
  timer = window.setTimeout(flush, 500);
}

/** Send queued events now and wait for the write, so folds can be re-read. */
export async function flushEvents(): Promise<void> {
  if (timer !== undefined) {
    clearTimeout(timer);
    timer = undefined;
  }
  dispatch();
  await inflight;
}

window.addEventListener("pagehide", flush);

export function resetSession(): void {
  flush();
  const fresh = `s-${crypto.randomUUID().replaceAll("-", "").slice(0, 16)}`;
  localStorage.setItem(SESSION_KEY, fresh);
  session.value = fresh;
}
