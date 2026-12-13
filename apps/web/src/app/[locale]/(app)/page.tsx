import { setRequestLocale } from "next-intl/server";
import { Dashboard } from "@/components/Dashboard";
import { unwrap } from "@/lib/api/errors";
import { serverApi } from "@/lib/api/server";

export default async function DashboardPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);

  // Both calls in parallel on the server: first paint already has real numbers and the chart.
  const api = await serverApi(locale);
  const [summary, trend] = await Promise.all([
    api.GET("/api/v1/analytics/summary").then(unwrap),
    api.GET("/api/v1/analytics/trend", { params: { query: { days: 30 } } }).then(unwrap),
  ]);

  return <Dashboard initialSummary={summary} initialTrend={trend} />;
}
