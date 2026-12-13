/**
 * Auth.js (NextAuth v5) with Keycloak, OIDC Authorization Code flow + PKCE.
 *
 * The Next.js server is a confidential client (it holds a client secret) and keeps tokens in
 * an encrypted, httpOnly session cookie. Access tokens are short-lived (5 min) and refreshed
 * here with the refresh token.
 */
import NextAuth from "next-auth";
import type { JWT } from "next-auth/jwt";
import Keycloak from "next-auth/providers/keycloak";

declare module "next-auth" {
  interface Session {
    accessToken?: string;
    error?: "RefreshTokenError";
  }
}

declare module "next-auth/jwt" {
  interface JWT {
    accessToken?: string;
    refreshToken?: string;
    expiresAt?: number;
    error?: "RefreshTokenError";
  }
}

async function refreshAccessToken(token: JWT): Promise<JWT> {
  try {
    const response = await fetch(
      `${process.env.AUTH_KEYCLOAK_ISSUER}/protocol/openid-connect/token`,
      {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({
          grant_type: "refresh_token",
          client_id: process.env.AUTH_KEYCLOAK_ID ?? "",
          client_secret: process.env.AUTH_KEYCLOAK_SECRET ?? "",
          refresh_token: token.refreshToken ?? "",
        }),
      },
    );
    const data = (await response.json()) as {
      access_token: string;
      refresh_token?: string;
      expires_in: number;
    };
    if (!response.ok) throw new Error("refresh failed");
    return {
      ...token,
      accessToken: data.access_token,
      refreshToken: data.refresh_token ?? token.refreshToken,
      expiresAt: Math.floor(Date.now() / 1000) + data.expires_in,
      error: undefined,
    };
  } catch {
    return { ...token, error: "RefreshTokenError" }; // forces a fresh login
  }
}

export const { handlers, auth, signIn, signOut } = NextAuth({
  providers: [Keycloak], // reads AUTH_KEYCLOAK_ID / _SECRET / _ISSUER from env
  session: { strategy: "jwt", maxAge: 8 * 60 * 60 }, // one working day
  callbacks: {
    async jwt({ token, account }) {
      if (account) {
        // First login: keep Keycloak's tokens inside our encrypted cookie.
        return {
          ...token,
          accessToken: account.access_token,
          refreshToken: account.refresh_token,
          expiresAt: account.expires_at,
        };
      }
      if (token.expiresAt && Date.now() < (token.expiresAt - 30) * 1000) return token;
      if (!token.refreshToken) return token;
      return refreshAccessToken(token);
    },
    async session({ session, token }) {
      // Trade-off (documented in docs/security.md): the access token is available to server
      // code via auth(). Browser code never calls the API directly; it goes through /bff.
      session.accessToken = token.accessToken;
      session.error = token.error;
      return session;
    },
  },
});
