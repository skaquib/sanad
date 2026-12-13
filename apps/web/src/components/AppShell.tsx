import { getTranslations } from "next-intl/server";
import type { ReactNode } from "react";
import { signOut } from "@/auth";
import { Link } from "@/i18n/navigation";
import { isDevAuth } from "@/lib/server-auth";
import { LocaleSwitcher } from "./LocaleSwitcher";
import { NavLink } from "./NavLink";

export async function AppShell({ locale, children }: { locale: string; children: ReactNode }) {
  const t = await getTranslations();
  const dev = isDevAuth();

  return (
    <>
      {/* WCAG 2.4.1 Bypass Blocks: first Tab stop jumps over the navigation. */}
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:start-2 focus:top-2 focus:z-50 focus:rounded focus:bg-surface focus:px-3 focus:py-2"
      >
        {t("app.skipToContent")}
      </a>
      <header className="border-b border-line/40 bg-surface">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-4 px-4 py-3">
          <Link href="/" className="text-lg font-bold text-brand-700">
            {t("app.name")}
          </Link>
          <nav aria-label={t("nav.label")} className="flex-1">
            <ul className="flex flex-wrap gap-1">
              <li><NavLink href="/">{t("nav.dashboard")}</NavLink></li>
              <li><NavLink href="/requests">{t("nav.requests")}</NavLink></li>
              <li><NavLink href="/requests/new">{t("nav.newRequest")}</NavLink></li>
            </ul>
          </nav>
          <LocaleSwitcher />
          {dev ? (
            <span className="rounded bg-warning-50 px-2 py-1 text-xs text-warning-800">{t("app.devMode")}</span>
          ) : (
            <form
              action={async () => {
                "use server";
                await signOut({ redirectTo: `/${locale}/signin` });
              }}
            >
              <button type="submit" className="text-sm text-brand-700 underline-offset-2 hover:underline">
                {t("app.signOut")}
              </button>
            </form>
          )}
        </div>
      </header>
      <main id="main" tabIndex={-1} className="mx-auto max-w-7xl px-4 py-6 focus:outline-none">
        {children}
      </main>
    </>
  );
}
