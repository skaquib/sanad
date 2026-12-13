"use client";

import { Badge, Button, Spinner } from "@sanad/ui";
import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { useDebounced } from "@/hooks/useDebounced";
import { useRequests, type RequestFilters } from "@/hooks/useRequests";
import { Link } from "@/i18n/navigation";
import { formatDateTime } from "@/lib/format";
import { PriorityBadge, StatusBadge } from "./Badges";
import { RequestFiltersBar } from "./RequestFiltersBar";

export function RequestsTable() {
  const t = useTranslations("requests");
  const locale = useLocale();
  const [filters, setFilters] = useState<RequestFilters>({ q: "", status: "", priority: "" });
  const debounced = useDebounced(filters);
  const query = useRequests(debounced);
  const rows = query.data?.pages.flatMap((p) => p.items) ?? [];

  return (
    <div className="space-y-4">
      <RequestFiltersBar value={filters} onChange={setFilters} />

      {/* Polite live region: screen readers hear the new count after filtering. */}
      <p aria-live="polite" className="text-sm text-ink-muted">
        {query.isPending ? t("loading") : t("count", { count: rows.length })}
      </p>

      <div className="overflow-x-auto rounded-lg border border-line/40 bg-surface">
        <table className="w-full text-sm">
          <caption className="sr-only">{t("title")}</caption>
          <thead className="bg-canvas text-start">
            <tr>
              {(["reference", "title", "status", "priority", "due"] as const).map((c) => (
                <th key={c} scope="col" className="px-3 py-2 text-start font-semibold">
                  {t(`columns.${c}`)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className="border-t border-line/30">
                <td className="px-3 py-2 font-mono">
                  <Link href={`/requests/${r.id}`} className="text-brand-700 underline-offset-2 hover:underline">
                    <bdi>{r.reference}</bdi>
                  </Link>
                </td>
                <td className="px-3 py-2">{r.title}</td>
                <td className="px-3 py-2"><StatusBadge status={r.status} /></td>
                <td className="px-3 py-2"><PriorityBadge priority={r.priority} /></td>
                <td className="px-3 py-2 whitespace-nowrap">
                  {formatDateTime(r.sla_due_at, locale)}
                  {r.sla_breached && <Badge tone="danger" className="ms-2">{t("breachedBadge")}</Badge>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!query.isPending && rows.length === 0 && <p className="p-6 text-center text-ink-muted">{t("empty")}</p>}
        {query.isPending && <div className="p-6 text-center"><Spinner label={t("loading")} /></div>}
      </div>

      {query.hasNextPage && (
        <Button variant="secondary" loading={query.isFetchingNextPage} onClick={() => query.fetchNextPage()}>
          {t("loadMore")}
        </Button>
      )}
    </div>
  );
}
