import type { Context } from "hono";

const ENGINE_URL = process.env.ENGINE_URL ?? "http://127.0.0.1:8787";

// Forward bytes unchanged, including the Python engine's PNG page images.
export async function forward(c: Context): Promise<Response> {
  const target = new URL(c.req.path, ENGINE_URL);
  target.search = new URL(c.req.url).search;

  const headers = new Headers();
  const contentType = c.req.header("content-type");
  if (contentType) headers.set("content-type", contentType);

  const method = c.req.method;
  const init: RequestInit = { method, headers };
  if (method !== "GET" && method !== "HEAD") {
    init.body = await c.req.arrayBuffer();
  }

  let response: Response;
  try {
    response = await fetch(target, init);
  } catch {
    return c.json({ error: "engine unavailable" }, 502);
  }

  const out = new Headers();
  out.set(
    "content-type",
    response.headers.get("content-type") ?? "application/octet-stream",
  );
  return new Response(response.body, { status: response.status, headers: out });
}
