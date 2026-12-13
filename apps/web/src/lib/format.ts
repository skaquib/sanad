/**
 * Locale-aware formatting with the built-in Intl API (no extra library, works offline).
 * Arabic gets Arabic month names; we keep Latin digits ("latn"), which is what most UAE
 * government portals use. Change numberingSystem to "arab" for Arabic-Indic digits.
 */
const TIME_ZONE = "Asia/Dubai";

function intlLocale(locale: string): string {
  return locale === "ar" ? "ar-AE-u-nu-latn" : "en-AE";
}

export function formatDateTime(value: string | Date, locale: string): string {
  return new Intl.DateTimeFormat(intlLocale(locale), {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: TIME_ZONE,
  }).format(new Date(value));
}

export function formatShortDate(value: string | Date, locale: string): string {
  return new Intl.DateTimeFormat(intlLocale(locale), {
    day: "numeric",
    month: "short",
    timeZone: TIME_ZONE,
  }).format(new Date(value));
}

export function formatNumber(value: number, locale: string): string {
  return new Intl.NumberFormat(intlLocale(locale)).format(value);
}
