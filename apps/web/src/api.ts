import type {
  Annotation,
  BookLines,
  BookListItem,
  BookMeta,
  BookPage,
  CheckResponse,
  DeckBuild,
  DeckCoverage,
  DeckSection,
  EventBatch,
  EventItem,
  EventReceipt,
  LearnerContext,
  LearnerState,
  LocateResponse,
  Mode,
  Problem,
  Prompt,
  SearchHit,
  SolveResponse,
} from "contracts";

const BASE = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8788";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, init);
  if (!response.ok) throw new Error(`${response.status} ${path}`);
  return (await response.json()) as T;
}

const jsonPost = <T>(path: string, body: unknown): Promise<T> =>
  request<T>(path, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });

export const api = {
  solve: (problem: string, mode: Mode) =>
    jsonPost<SolveResponse>("/solve", { problem, mode }),

  check: (problem: string, answer: string, mode: Mode = "clearest") =>
    jsonPost<CheckResponse>("/check", { problem, answer, mode }),

  problems: async (section?: string) =>
    (
      await request<{ items: Problem[] }>(
        `/problems${section ? `?section=${encodeURIComponent(section)}` : ""}`,
      )
    ).items,

  prompts: async () => (await request<{ items: Prompt[] }>("/prompts")).items,

  books: () => request<{ items: BookListItem[]; default: string | null }>("/books"),

  importBook: (file: File) =>
    request<{ id: string; title: string; page_count: number }>(
      `/books/import?name=${encodeURIComponent(file.name)}`,
      { method: "POST", headers: { "content-type": "application/pdf" }, body: file },
    ),

  bookMeta: (book?: string) =>
    request<BookMeta>(`/book/meta${book ? `?book=${encodeURIComponent(book)}` : ""}`),

  bookPage: (page: number, book?: string) =>
    request<BookPage>(
      `/book/page/${page}${book ? `?book=${encodeURIComponent(book)}` : ""}`,
    ),

  bookSearch: (query: string, book?: string) =>
    request<{ items: SearchHit[] }>(
      `/book/search?q=${encodeURIComponent(query)}${book ? `&book=${encodeURIComponent(book)}` : ""}`,
    ),

  bookLines: (page: number, book?: string) =>
    request<BookLines>(
      `/book/page/${page}/lines${book ? `?book=${encodeURIComponent(book)}` : ""}`,
    ),

  locate: (query: string, book?: string) =>
    request<LocateResponse>(
      `/book/locate?q=${encodeURIComponent(query)}${book ? `&book=${encodeURIComponent(book)}` : ""}`,
    ),

  deckCoverage: (book?: string) =>
    request<{ sections: DeckCoverage[] }>(
      `/book/steps${book ? `?book=${encodeURIComponent(book)}` : ""}`,
    ),

  deckSection: (section: string, book?: string) =>
    request<DeckSection>(
      `/book/steps/${encodeURIComponent(section)}${book ? `?book=${encodeURIComponent(book)}` : ""}`,
    ),

  deckBuild: (book?: string, section?: string) =>
    jsonPost<DeckBuild>("/book/steps/build", {
      ...(book ? { book } : {}),
      ...(section ? { section } : {}),
    }),

  pageImage: (page: number, book?: string) =>
    `${BASE}/book/page/${page}.png${book ? `?book=${encodeURIComponent(book)}` : ""}`,

  events: (batch: EventBatch) => jsonPost<EventReceipt>("/events", batch),

  learnerState: (session: string) =>
    request<LearnerState>(`/learner/${encodeURIComponent(session)}/state`),

  learnerContext: (session: string) =>
    request<LearnerContext>(`/learner/${encodeURIComponent(session)}/context`),

  annotations: (session: string, book?: string) =>
    request<{ items: Annotation[] }>(
      `/annotations/${encodeURIComponent(session)}${book ? `?book=${encodeURIComponent(book)}` : ""}`,
    ),
};

export type { EventItem };
