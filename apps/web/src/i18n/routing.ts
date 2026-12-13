import { defineRouting } from "next-intl/routing";

export const locales = ["en"] as const; // Arabic is added in phase 6
export type Locale = (typeof locales)[number];

export const routing = defineRouting({
  locales,
  defaultLocale: "en",
  localePrefix: "always", // /en/requests, /ar/requests → shareable links keep the language
});

/** Arabic (and other RTL scripts) flip the whole layout. */
export function directionOf(locale: string): "rtl" | "ltr" {
  return locale === "ar" ? "rtl" : "ltr";
}
