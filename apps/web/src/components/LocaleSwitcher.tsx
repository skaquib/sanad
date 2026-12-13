"use client";

import { useLocale, useTranslations } from "next-intl";
import { Link, usePathname } from "@/i18n/navigation";

/** Switches language but keeps the user on the same page. */
export function LocaleSwitcher() {
  const t = useTranslations("app");
  const locale = useLocale();
  const pathname = usePathname();
  const target = locale === "ar" ? "en" : "ar";

  return (
    <Link
      href={pathname}
      locale={target}
      // lang/hrefLang: screen readers pronounce "العربية" with an Arabic voice.
      lang={target}
      hrefLang={target}
      className="rounded border border-line px-3 py-1 text-sm hover:bg-canvas"
    >
      <span className="sr-only">{t("language")}: </span>
      {t("switchTo")}
    </Link>
  );
}
