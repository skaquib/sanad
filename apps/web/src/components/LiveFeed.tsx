"use client";

import { Card } from "@sanad/ui";
import { useLocale, useTranslations } from "next-intl";
import { useLiveEvents } from "@/hooks/useLiveEvents";
import { Link } from "@/i18n/navigation";
import { formatDateTime } from "@/lib/format";
import { StatusBadge } from "./Badges";

export function LiveFeed() {
  const t = useTranslations("dashboard");
  const locale = useLocale();
  const { events, state } = useLiveEvents();

  return (
    <Card>
      <div className="mb-3 flex items-center justify-between">
        <h2 className="font-semibold">{t("live")}</h2>
        <span className="flex items-center gap-2 text-xs text-ink-muted">
          <span
            aria-hidden="true"
            className={
              state === "open"
                ? "h-2 w-2 rounded-full bg-success-800"
                : "h-2 w-2 rounded-full bg-warning-800"
            }
          />
          {state === "open" ? t("liveConnected") : t("liveReconnecting")}
        </span>
      </div>
      {/* role="log" on a wrapper (not on the <ol>, which would lose its list semantics):
          screen readers announce new entries politely, without re-reading the whole list. */}
      <div role="log" aria-live="polite" aria-relevant="additions">
        <ol className="space-y-2 text-sm">
          {events.length === 0 && <li className="text-ink-muted">{t("liveEmpty")}</li>}
          {events.map((e, i) => (
            <li
              key={`${e.request_id}-${e.occurred_at}-${i}`}
              className="flex flex-wrap items-center gap-2"
            >
              <Link
                href={`/requests/${e.request_id}`}
                className="font-mono text-brand-700 hover:underline"
              >
                <bdi>{e.reference}</bdi>
              </Link>
              <StatusBadge status={e.status} />
              <time dateTime={e.occurred_at} className="text-xs text-ink-muted">
                {formatDateTime(e.occurred_at, locale)}
              </time>
            </li>
          ))}
        </ol>
      </div>
    </Card>
  );
}
