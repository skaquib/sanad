// Next.js 16 "proxy" (formerly middleware): runs before every matched request.
// Here it detects the user's language and redirects "/" → "/en" or "/ar".
import createMiddleware from "next-intl/middleware";
import { routing } from "./i18n/routing";

export default createMiddleware(routing);

export const config = {
  // Skip API routes, the BFF proxy, Next internals and static files.
  matcher: ["/((?!api|bff|_next|_vercel|.*\\..*).*)"],
};
