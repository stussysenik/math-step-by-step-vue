<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { useRoute } from "vue-router";
import type { BookMeta, BookPage, SearchHit } from "contracts";
import { api } from "../api.ts";
import { track } from "../session.ts";

type ShelfState = "loading" | "empty" | "content" | "error";

const route = useRoute();
const shelf = ref<ShelfState>("loading");
const books = ref<BookMeta[]>([]);
const bookId = ref<string | null>(null);
const meta = ref<BookMeta | null>(null);
const page = ref(1);
const pageData = ref<BookPage | null>(null);
const query = ref("");
const hits = ref<SearchHit[]>([]);
const view = ref<"text" | "image">("text");
const importing = ref(false);
const error = ref<string | null>(null);

async function loadBooks(): Promise<void> {
  shelf.value = "loading";
  try {
    const result = await api.books();
    books.value = result.items;
    bookId.value = result.default ?? result.items[0]?.id ?? null;
    shelf.value = result.items.length ? "content" : "empty";
    const linked = Number(route.query.page);
    if (Number.isInteger(linked) && linked >= 1) page.value = linked;
    if (bookId.value) await loadMeta();
  } catch {
    shelf.value = "error";
  }
}

async function loadMeta(): Promise<void> {
  if (!bookId.value) return;
  error.value = null;
  try {
    meta.value = await api.bookMeta(bookId.value);
    page.value = Math.min(Math.max(page.value, 1), meta.value.page_count);
    await loadPage();
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Book unavailable";
  }
}

async function loadPage(): Promise<void> {
  if (!bookId.value) return;
  error.value = null;
  try {
    pageData.value = await api.bookPage(page.value, bookId.value);
    track({
      verb: "page_view",
      page: page.value,
      section: pageData.value.section ?? undefined,
      object: bookId.value,
    });
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Page unavailable";
  }
}

async function go(delta: number): Promise<void> {
  if (!meta.value) return;
  const next = Math.min(Math.max(page.value + delta, 1), meta.value.page_count);
  if (next === page.value) return;
  page.value = next;
  await loadPage();
}

function jump(target: number): void {
  page.value = target;
  void loadPage();
}

async function search(): Promise<void> {
  if (query.value.trim().length < 2) {
    hits.value = [];
    return;
  }
  try {
    hits.value = (await api.bookSearch(query.value, bookId.value ?? undefined)).items;
    track({ verb: "search", payload: { query: query.value, hits: hits.value.length } });
  } catch {
    hits.value = [];
  }
}

async function importPdf(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (!file) return;
  importing.value = true;
  error.value = null;
  try {
    await api.importBook(file);
    page.value = 1;
    await loadBooks();
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : "Import failed";
  } finally {
    importing.value = false;
    input.value = "";
  }
}

watch(bookId, () => {
  page.value = 1;
  hits.value = [];
  void loadMeta();
});

onMounted(() => {
  void loadBooks();
  track({ verb: "page_view", section: "Reader" });
});
</script>

<template>
  <div class="reader">
    <aside class="controls">
      <section class="block">
        <div class="head">
          <span class="micro">Shelf</span>
          <span class="mono count">{{ books.length }}</span>
        </div>
        <div v-if="shelf === 'loading'" class="message">Loading shelf</div>
        <div v-else-if="shelf === 'error'" class="message">
          <span>Shelf unavailable</span>
          <button type="button" class="retry" @click="loadBooks">Retry</button>
        </div>
        <div v-else-if="shelf === 'empty'" class="message">
          <span>No books yet</span>
          <label class="import">
            {{ importing ? "Importing" : "Import PDF" }}
            <input type="file" accept="application/pdf" :disabled="importing" @change="importPdf" />
          </label>
        </div>
        <div v-else class="list">
          <button
            v-for="book in books"
            :key="book.id"
            type="button"
            class="item"
            :class="{ active: book.id === bookId }"
            @click="bookId = book.id"
          >
            <span>{{ book.title }}</span>
            <span class="mono small">{{ book.page_count }}</span>
          </button>
          <label class="import">
            {{ importing ? "Importing" : "Import PDF" }}
            <input type="file" accept="application/pdf" :disabled="importing" @change="importPdf" />
          </label>
        </div>
      </section>

      <section v-if="meta" class="block">
        <div class="micro">Contents</div>
        <div class="list toc">
          <button
            v-for="entry in meta.toc"
            :key="entry.id"
            type="button"
            class="item"
            :class="{ active: page >= entry.start && page <= entry.end }"
            @click="jump(entry.start)"
          >
            <span :style="{ paddingLeft: `${(entry.level - 1) * 8}px` }">{{ entry.title }}</span>
            <span class="mono small">{{ entry.start }}</span>
          </button>
        </div>
      </section>

      <section v-if="meta" class="block">
        <div class="micro">Find</div>
        <input
          v-model="query"
          class="input mono"
          type="search"
          placeholder="term"
          aria-label="Search book"
          @keydown.enter="search"
        />
        <button type="button" class="action" @click="search">Search</button>
        <div class="list">
          <button
            v-for="hit in hits"
            :key="hit.page"
            type="button"
            class="hit"
            @click="jump(hit.page)"
          >
            <span class="micro">p{{ hit.page }} · {{ hit.section ?? "—" }}</span>
            <span class="snippet">{{ hit.snippet }}</span>
          </button>
          <div v-if="query.length >= 2 && !hits.length" class="message">No matches</div>
        </div>
      </section>
    </aside>

    <section class="work">
      <div class="head">
        <span class="micro">{{ meta?.title ?? "Reader" }}</span>
        <div class="modes" role="group" aria-label="View">
          <button
            v-for="option in ['text', 'image'] as const"
            :key="option"
            type="button"
            class="mode"
            :class="{ active: view === option }"
            :aria-pressed="view === option"
            @click="view = option"
          >
            {{ option }}
          </button>
        </div>
      </div>

      <div v-if="error" class="message error">{{ error }}</div>
      <div v-else-if="shelf === 'empty'" class="message">
        Import a PDF to read it here
      </div>
      <article v-else-if="pageData" class="page">
        <img
          v-if="view === 'image'"
          class="page-image"
          :src="api.pageImage(page, bookId ?? undefined)"
          :alt="`Page ${page}`"
        />
        <p v-else class="page-text">{{ pageData.text }}</p>
      </article>
      <div v-else class="message">Page unavailable</div>
    </section>

    <aside class="state">
      <div class="block">
        <div class="micro">Page</div>
        <div class="pager">
          <button type="button" class="step" aria-label="Previous page" @click="go(-1)">−</button>
          <span class="mono value">{{ page }}</span>
          <button type="button" class="step" aria-label="Next page" @click="go(1)">+</button>
        </div>
        <span class="micro">of {{ meta?.page_count ?? 0 }}</span>
      </div>
      <div class="block">
        <div class="micro">Section</div>
        <div class="value">{{ pageData?.section ?? "—" }}</div>
      </div>
      <div class="block">
        <div class="micro">View</div>
        <div class="value">{{ view }}</div>
      </div>
      <footer class="footer micro">SymPy · local · free</footer>
    </aside>
  </div>
</template>

<style scoped>
.reader {
  display: grid;
  grid-template-columns: var(--rail) minmax(0, 1fr) var(--state);
  gap: var(--space-4);
  max-width: 1440px;
  margin: 0 auto;
  padding: var(--space-4);
  align-items: start;
}

.controls {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  min-width: 0;
}

.block {
  display: flex;
  flex-direction: column;
  gap: var(--gutter);
  min-width: 0;
}

.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--gutter);
}

.count {
  font-size: var(--text-micro);
  color: var(--ink-secondary);
}

.message {
  font-size: var(--text-chrome);
  color: var(--ink-secondary);
}

.message.error {
  color: var(--refused);
}

.retry,
.action,
.import,
.step {
  height: var(--row);
  padding: 0 var(--gutter);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--paper);
  color: var(--ink);
  font-size: var(--text-chrome);
}

.import {
  display: inline-flex;
  align-items: center;
  cursor: pointer;
}

.import input {
  display: none;
}

.list {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  max-height: 220px;
  overflow: auto;
}

.item,
.hit {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--gutter);
  min-height: var(--row);
  padding: var(--space-1) var(--gutter);
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  background: transparent;
  color: var(--ink);
  font-size: var(--text-chrome);
  text-align: left;
}

.item:hover,
.hit:hover {
  background: var(--surface);
}

.item.active {
  background: var(--accent-soft);
  border-color: var(--accent);
  color: var(--accent);
}

.small {
  font-size: var(--text-micro);
  color: var(--ink-secondary);
}

.hit {
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-1);
}

.snippet {
  font-size: var(--text-chrome);
  color: var(--ink-secondary);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.input {
  width: 100%;
  height: var(--row);
  padding: 0 var(--gutter);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--paper);
  font-size: var(--text-chrome);
}

.work {
  display: flex;
  flex-direction: column;
  gap: var(--gutter);
  min-width: 0;
}

.modes {
  display: flex;
  gap: var(--space-1);
}

.mode {
  height: var(--row);
  padding: 0 var(--space-3);
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--paper);
  color: var(--ink-secondary);
  font-size: var(--text-chrome);
}

.mode.active {
  background: var(--accent-soft);
  border-color: var(--accent);
  color: var(--accent);
}

.page {
  border: 1px solid var(--hairline);
  border-radius: var(--radius-md);
  background: var(--surface);
  padding: var(--space-4);
  min-height: 240px;
}

.page-text {
  margin: 0;
  white-space: pre-wrap;
  font-size: var(--text-body);
  line-height: 1.7;
}

.page-image {
  display: block;
  max-width: 100%;
  height: auto;
  margin: 0 auto;
}

.state {
  display: flex;
  flex-direction: column;
  gap: var(--gutter);
  border-left: 1px solid var(--hairline);
  padding-left: var(--space-3);
}

.pager {
  display: flex;
  align-items: center;
  gap: var(--gutter);
}

.step {
  width: 24px;
  padding: 0;
  display: grid;
  place-items: center;
}

.value {
  font-size: var(--text-body);
}

.footer {
  margin-top: var(--space-2);
  text-align: right;
}

@media (max-width: 1080px) {
  .reader {
    grid-template-columns: 240px minmax(0, 1fr);
  }

  .state {
    grid-column: 1 / -1;
    border-left: 0;
    border-top: 1px solid var(--hairline);
    padding-left: 0;
    flex-direction: row;
    flex-wrap: wrap;
    gap: var(--space-4);
  }
}

@media (max-width: 720px) {
  .reader {
    grid-template-columns: minmax(0, 1fr);
  }

  .controls {
    order: 2;
  }
}
</style>
