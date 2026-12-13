"use client";

import createClient from "openapi-fetch";
import type { paths } from "./schema";

/**
 * Typed client for Client Components. Calls go to the same-origin BFF proxy (/bff),
 * which attaches the user's token server-side. Paths and bodies are checked by TypeScript
 * against the OpenAPI contract: a typo in a URL or field is a compile error.
 */
export const browserApi = createClient<paths>({ baseUrl: "/bff" });
