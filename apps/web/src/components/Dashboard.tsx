"use client";

import { Card } from "@sanad/ui";
import { useQuery } from "@tanstack/react-query";
import dynamic from "next/dynamic";
import { useLocale, useTranslations } from "next-intl";
import { browserApi } from "@/lib/api/browser";
import { unwrap } from "@/lib/api/errors";
import { PRIORITIES, type AnalyticsSummary, type AnalyticsTrend } from "@/lib/api/types";
import { formatDateTime, formatNumber } from "@/lib/format";
import { PriorityBadge } from "./Badges";
import { KpiCards } from "./KpiCards";
import { LiveFeed } from "./LiveFeed";

// Code-splitting: D3 + the chart load in their own chunk, after the KPIs are already visible.
const TrendChart = dynamic(() => import("./TrendChart").then((m) => m.TrendChart), {
  ssr: false,
  loading: () => <div className="h-[260px] animate-pulse rounded bg-canvas" />,
});

/**
 * Server Component passes the first data (instant paint); React Query then owns it:
 * background refresh every 30s, and immediately when a live event arrives.
 */
export function Dashboard({ initialSummary, initialTrend }: { initialSummary: AnalyticsSummary; initialTrend: AnalyticsTrend }) {
  const t = useTranslations("dashboard");
  const locale = useLocale();

  const summary = useQuery({
    queryKey: ["analytics", "summary"],
    queryFn: async () => unwrap(await browserApi.GET("/api/v1/analytics/summary")),
    initialData: initialSummary,
    refetchInterval: 30_000,
  });
  const trend = useQuery({
    queryKey: ["analytics", "trend", 30],
    queryFn: async () => unwrap(await browserApi.GET("/api/v1/analytics/trend", { params: { query: { days: 30 } } })),
    initialData: initialTrend,
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h1 className="text-2xl font-bold">{t("title")}</h1>
        <p className="text-xs text-ink-muted">
          {t("updatedAt", { time: formatDateTime(summary.data.generated_at, locale) })}
        </p>
      </div>

      <KpiCards summary={summary.data} locale={locale} />

      <div className="grid gap-6 lg:grid-cols-[2fr_1fr]">
        <Card>
          <TrendChart points={trend.data.points} />
        </Card>
        <div className="space-y-6">
          <Card>
            <h2 className="mb-3 font-semibold">{t("byPriority")}</h2>
            <ul className="space-y-2">
              {[...PRIORITIES].reverse().map((p) => (
                <li key={p} className="flex items-center justify-between">
                  <PriorityBadge priority={p} />
                  <span className="tabular-nums">{formatNumber(summary.data.by_priority[p] ?? 0, locale)}</span>
                </li>
              ))}
            </ul>
          </Card>
          <LiveFeed />
        </div>
      </div>
    </div>
  );
}
