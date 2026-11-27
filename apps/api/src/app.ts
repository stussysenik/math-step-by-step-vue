import { Hono } from "hono";
import { cors } from "hono/cors";
import { z } from "zod";
import { forward } from "./services/engine.ts";
import { annotations, context, record, state } from "./services/learner.ts";

const EventBatchSchema = z.object({
  session: z.string().min(8).max(64),
  subject: z.string().max(40).optional().default("book"),
  events: z
    .array(
      z.object({
        verb: z.string().min(1),
        ts: z.string().optional(),
        page: z.number().int().optional(),
        section: z.string().optional(),
        object: z.string().optional(),
        payload: z.record(z.string(), z.unknown()).optional().default({}),
      }),
    )
    .max(200),
});

const EngineUrl = process.env.ENGINE_URL ?? "http://127.0.0.1:8787";

const app = new Hono();

// Local development only; tighten origins before any hosted deployment.
app.use("*", cors());

app.get("/health", (c) =>
  c.json({ ok: true, service: "api", engine: EngineUrl }),
);

app.post("/events", async (c) => {
  const parsed = EventBatchSchema.safeParse(await c.req.json());
  if (!parsed.success) return c.json({ error: "invalid event batch" }, 400);
  return c.json(await record(parsed.data));
});

app.get("/annotations/:session", async (c) => {
  const book = c.req.query("book") ?? null;
  return c.json({ items: await annotations(c.req.param("session"), book) });
});

app.get("/learner/:session/state", async (c) =>
  c.json(await state(c.req.param("session"))),
);

app.get("/learner/:session/context", async (c) =>
  c.json(await context(c.req.param("session"))),
);

for (const path of [
  "/solve",
  "/compute",
  "/claim",
  "/check",
  "/problems",
  "/sources",
  "/prompts",
  "/books",
  "/books/import",
]) {
  app.all(path, (c) => forward(c));
}
app.all("/book", (c) => forward(c));
app.all("/book/*", (c) => forward(c));

export default app;
