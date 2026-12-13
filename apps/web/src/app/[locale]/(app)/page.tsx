import { getTranslations, setRequestLocale } from "next-intl/server";
import { KpiCards } from "@/components/KpiCards";
import { serverApi } from "@/lib/api/server";
import { unwrap } from "@/lib/api/errors";

export default async function DashboardPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("dashboard");

  // Rendered on the server: the first paint already has real numbers (no loading spinner).
  const api = await serverApi(locale);
  const summary = unwrap(await api.GET("/api/v1/analytics/summary"));

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">{t("title")}</h1>
      <KpiCards summary={summary} locale={locale} />
    </div>
  );
}
