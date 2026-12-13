/**
 * BFF (backend-for-frontend) proxy: browser → same-origin /bff/api/v1/... → API.
 *
 * Why: the browser never holds or sends the access token, there is no CORS to configure,
 * and the API can stay on an internal network (important for on-prem installs).
 * Streams the response body, so Server-Sent Events pass straight through.
 */
import type { NextRequest } from "next/server";
import { getApiToken } from "@/lib/server-auth";

export const dynamic = "force-dynamic";

const API_URL = process.env.SANAD_API_URL ?? "http://localhost:8000";
const FORWARD_REQUEST_HEADERS = ["content-type", "accept", "idempotency-key", "x-request-id", "last-event-id"];
const FORWARD_RESPONSE_HEADERS = ["content-type", "x-request-id", "retry-after", "idempotent-replayed", "cache-control"];

function problem(status: number, title: string): Response {
  return Response.json({ type: "about:blank", title, status }, {
    status,
    headers: { "content-type": "application/problem+json" },
  });
}

async function proxy(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }): Promise<Response> {
  const { path } = await ctx.params;
  // Allow-list: only the versioned business API can be reached through the proxy (no SSRF).
  if (path[0] !== "api" || path[1] !== "v1" || path.some((p) => p === ".." || p.includes("/"))) {
    return problem(404, "Not found");
  }

  const auth = await getApiToken();
  if (!auth.ok) return problem(401, "Session expired");

  const target = new URL(`${API_URL}/${path.map(encodeURIComponent).join("/")}`);
  target.search = req.nextUrl.search;

  const headers = new Headers();
  for (const name of FORWARD_REQUEST_HEADERS) {
    const value = req.headers.get(name);
    if (value) headers.set(name, value);
  }
  if (auth.token) headers.set("authorization", `Bearer ${auth.token}`);

  const hasBody = !["GET", "HEAD"].includes(req.method);
  const upstream = await fetch(target, {
    method: req.method,
    headers,
    body: hasBody ? await req.arrayBuffer() : undefined,
    cache: "no-store",
    signal: req.signal, // browser disconnects → upstream SSE connection closes too
  });

  const responseHeaders = new Headers();
  for (const name of FORWARD_RESPONSE_HEADERS) {
    const value = upstream.headers.get(name);
    if (value) responseHeaders.set(name, value);
  }
  return new Response(upstream.body, { status: upstream.status, headers: responseHeaders });
}

export { proxy as GET, proxy as PATCH, proxy as POST };
