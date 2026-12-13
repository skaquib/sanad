import "server-only";
import { auth } from "@/auth";

/** Local-only shortcut: run the UI without Keycloak (API must use SANAD_AUTH_MODE=dev). */
export function isDevAuth(): boolean {
  return process.env.SANAD_WEB_AUTH_MODE === "dev" && process.env.NODE_ENV !== "production";
}

export type TokenResult = { ok: true; token: string | null } | { ok: false };

/** Access token for calling the API on behalf of the signed-in user. */
export async function getApiToken(): Promise<TokenResult> {
  if (isDevAuth()) return { ok: true, token: null };
  const session = await auth();
  if (!session?.accessToken || session.error) return { ok: false };
  return { ok: true, token: session.accessToken };
}
