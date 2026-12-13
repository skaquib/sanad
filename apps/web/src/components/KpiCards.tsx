import { Stat } from "@sanad/ui";
import { useTranslations } from "next-intl";
import type { AnalyticsSummary } from "@/lib/api/types";
import { formatNumber } from "@/lib/format";

export function KpiCards({ summary, locale }: { summary: AnalyticsSummary; locale: string }) {
  const t = useTranslations("dashboard");
  const n = (v: number) => formatNumber(v, locale);
  return (
    <section aria-labelledby="kpi-heading">
      <h2 id="kpi-heading" className="sr-only">
        {t("title")}
      </h2>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label={t("openRequests")} value={n(summary.total_open)} />
        <Stat
          label={t("breached")}
          value={n(summary.breached_open)}
          tone={summary.breached_open > 0 ? "danger" : "default"}
        />
        <Stat
          label={t("atRisk")}
          value={n(summary.at_risk_open)}
          tone={summary.at_risk_open > 0 ? "warning" : "default"}
        />
        <Stat
          label={t("avgResolution")}
          value={
            summary.avg_resolution_hours == null
              ? t("noData")
              : t("hours", { value: formatNumber(summary.avg_resolution_hours, locale) })
          }
        />
      </div>
    </section>
  );
}
