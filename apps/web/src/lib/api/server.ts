import "server-only";
import createClient from "openapi-fetch";
import { redirect } from "next/navigation";
import { getApiToken } from "@/lib/server-auth";
import type { paths } from "./schema";

const API_URL = process.env.SANAD_API_URL ?? "http://localhost:8000";

/** Typed client for Server Components / Server Actions, authenticated as the current user. */
export async function serverApi(locale: string) {
  const auth = await getApiToken();
  if (!auth.ok) redirect(`/${locale}/signin`);

  const client = createClient<paths>({ baseUrl: API_URL, cache: "no-store" });
  client.use({
    onRequest({ request }) {
      if (auth.token) request.headers.set("authorization", `Bearer ${auth.token}`);
      return request;
    },
  });
  return client;
}
