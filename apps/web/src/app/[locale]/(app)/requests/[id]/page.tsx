import { Card } from "@sanad/ui";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { notFound } from "next/navigation";
import { PriorityBadge, StatusBadge } from "@/components/Badges";
import { TransitionActions } from "@/components/TransitionActions";
import { Link } from "@/i18n/navigation";
import { ApiError, unwrap } from "@/lib/api/errors";
import { serverApi } from "@/lib/api/server";
import { formatDateTime } from "@/lib/format";

export default async function RequestDetailPage({
  params,
}: {
  params: Promise<{ locale: string; id: string }>;
}) {
  const { locale, id } = await params;
  setRequestLocale(locale);
  const t = await getTranslations();
  const api = await serverApi(locale);

  const path = { params: { path: { request_id: id } } };
  let request, events;
  try {
    // Two independent calls in parallel, not one after the other.
    [request, events] = await Promise.all([
      api.GET("/api/v1/requests/{request_id}", path).then(unwrap),
      api.GET("/api/v1/requests/{request_id}/events", path).then(unwrap),
    ]);
  } catch (e) {
    if (e instanceof ApiError && (e.status === 404 || e.status === 422)) notFound();
    throw e;
  }

  const fields: [string, React.ReactNode][] = [
    [t("detail.fields.status"), <StatusBadge key="s" status={request.status} />],
    [t("detail.fields.priority"), <PriorityBadge key="p" priority={request.priority} />],
    [t("detail.fields.category"), t(`category.${request.category}`)],
    [
      t("detail.fields.requester"),
      // Name and email on separate lines: mixing Latin text and brackets inside an Arabic
      // paragraph makes the bidi algorithm move the brackets.
      <span key="r" className="block">
        <bdi>{request.requester_name}</bdi>
        <span className="block text-xs text-ink-muted">
          <bdi dir="ltr">{request.requester_email}</bdi>
        </span>
      </span>,
    ],
    [t("detail.fields.assignee"), request.assignee_id ?? t("detail.unassigned")],
    [t("detail.fields.due"), formatDateTime(request.sla_due_at, locale)],
  ];

  return (
    <div className="space-y-6">
      <Link href="/requests" className="text-sm text-brand-700 hover:underline">
        <span aria-hidden="true" className="inline-block rtl:rotate-180">←</span> {t("detail.back")}
      </Link>
      <header>
        <p className="font-mono text-sm text-ink-muted">
          <bdi>{request.reference}</bdi>
        </p>
        <h1 className="text-2xl font-bold">{request.title}</h1>
      </header>

      <div className="grid gap-6 lg:grid-cols-[2fr_1fr]">
        <Card className="space-y-4">
          <dl className="grid gap-3 sm:grid-cols-2">
            {fields.map(([label, value]) => (
              <div key={label}>
                <dt className="text-xs text-ink-muted">{label}</dt>
                <dd className="mt-1 text-sm">{value}</dd>
              </div>
            ))}
          </dl>
          {request.description && (
            <div>
              <h2 className="text-xs text-ink-muted">{t("detail.fields.description")}</h2>
              <p className="mt-1 whitespace-pre-wrap text-sm">{request.description}</p>
            </div>
          )}
          <TransitionActions id={request.id} status={request.status} version={request.version} />
        </Card>

        <Card>
          <h2 className="mb-3 font-semibold">{t("detail.timeline")}</h2>
          <ol className="space-y-3 border-s border-line/50 ps-4">
            {events.map((e) => (
              <li key={e.id} className="text-sm">
                <p className="font-medium"><bdi>{e.event_type}</bdi></p>
                <p className="text-xs text-ink-muted">
                  <bdi>{e.actor}</bdi> · <time dateTime={e.created_at}>{formatDateTime(e.created_at, locale)}</time>
                </p>
              </li>
            ))}
          </ol>
        </Card>
      </div>
    </div>
  );
}
