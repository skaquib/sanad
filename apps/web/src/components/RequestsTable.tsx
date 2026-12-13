"use client";

/**
 * Data-intensive table: TanStack Table (headless: sorting, columns) + TanStack Virtual
 * (only the ~20 visible rows exist in the DOM, even with 10,000 loaded).
 * Scrolling near the bottom fetches the next cursor page automatically.
 */
import { Badge, Spinner, cn } from "@sanad/ui";
import {
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  useReactTable,
  type ColumnDef,
  type SortingState,
} from "@tanstack/react-table";
import { useVirtualizer } from "@tanstack/react-virtual";
import { useLocale, useTranslations } from "next-intl";
import { useEffect, useMemo, useRef, useState } from "react";
import { useDebounced } from "@/hooks/useDebounced";
import { useRequests, type RequestFilters } from "@/hooks/useRequests";
import { Link } from "@/i18n/navigation";
import type { ServiceRequest } from "@/lib/api/types";
import { formatDateTime } from "@/lib/format";
import { PriorityBadge, StatusBadge } from "./Badges";
import { RequestFiltersBar } from "./RequestFiltersBar";

const ROW_HEIGHT = 48;
const GRID = "grid grid-cols-[10rem_minmax(12rem,1fr)_8rem_7rem_17rem]";
const PRIORITY_RANK = { low: 0, medium: 1, high: 2, critical: 3 } as const;

export function RequestsTable() {
  const t = useTranslations("requests");
  const locale = useLocale();
  const [filters, setFilters] = useState<RequestFilters>({ q: "", status: "", priority: "" });
  const [sorting, setSorting] = useState<SortingState>([]);
  const query = useRequests(useDebounced(filters));
  const data = useMemo(() => query.data?.pages.flatMap((p) => p.items) ?? [], [query.data]);

  const columns = useMemo<ColumnDef<ServiceRequest>[]>(
    () => [
      {
        id: "reference",
        accessorKey: "reference",
        header: t("columns.reference"),
        cell: ({ row }) => (
          <Link href={`/requests/${row.original.id}`} className="font-mono text-brand-700 hover:underline">
            <bdi>{row.original.reference}</bdi>
          </Link>
        ),
      },
      { id: "title", accessorKey: "title", header: t("columns.title"), enableSorting: false },
      {
        id: "status",
        accessorKey: "status",
        header: t("columns.status"),
        cell: ({ row }) => <StatusBadge status={row.original.status} />,
      },
      {
        id: "priority",
        accessorFn: (r) => PRIORITY_RANK[r.priority],
        header: t("columns.priority"),
        cell: ({ row }) => <PriorityBadge priority={row.original.priority} />,
      },
      {
        id: "due",
        accessorKey: "sla_due_at",
        header: t("columns.due"),
        cell: ({ row }) => (
          <span className="whitespace-nowrap">
            {formatDateTime(row.original.sla_due_at, locale)}
            {row.original.sla_breached && <Badge tone="danger" className="ms-2">{t("breachedBadge")}</Badge>}
          </span>
        ),
      },
    ],
    [t, locale],
  );

  // TanStack's hook returns functions React Compiler can't memoize; that's expected here.
  // eslint-disable-next-line react-hooks/incompatible-library
  const table = useReactTable({
    data,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });
  const rows = table.getRowModel().rows;

  const scrollRef = useRef<HTMLDivElement>(null);
  const virtualizer = useVirtualizer({
    count: rows.length,
    getScrollElement: () => scrollRef.current,
    estimateSize: () => ROW_HEIGHT,
    overscan: 10,
  });
  const items = virtualizer.getVirtualItems();
  const lastIndex = items.at(-1)?.index ?? 0;

  // Infinite scroll: when the last rendered row is close to the end, fetch the next page.
  const { hasNextPage, isFetchingNextPage, fetchNextPage } = query;
  useEffect(() => {
    if (hasNextPage && !isFetchingNextPage && lastIndex >= rows.length - 15) void fetchNextPage();
  }, [lastIndex, rows.length, hasNextPage, isFetchingNextPage, fetchNextPage]);

  return (
    <div className="space-y-4">
      <RequestFiltersBar value={filters} onChange={setFilters} />
      <p aria-live="polite" className="text-sm text-ink-muted">
        {query.isPending ? t("loading") : t("count", { count: data.length })}
      </p>

      <div
        ref={scrollRef}
        // Scrollable region must be focusable so keyboard users can scroll it (WCAG 2.1.1).
        tabIndex={0}
        role="region"
        aria-label={t("title")}
        className="h-[600px] overflow-auto rounded-lg border border-line/40 bg-surface"
      >
        <table className="grid w-full min-w-[56rem] text-sm" aria-rowcount={data.length + 1}>
          <thead className="sticky top-0 z-10 grid bg-canvas">
            {table.getHeaderGroups().map((group) => (
              <tr key={group.id} className={GRID} aria-rowindex={1}>
                {group.headers.map((header) => {
                  const sorted = header.column.getIsSorted();
                  return (
                    <th
                      key={header.id}
                      scope="col"
                      aria-sort={sorted === "asc" ? "ascending" : sorted === "desc" ? "descending" : undefined}
                      className="px-3 py-2 text-start font-semibold"
                    >
                      {header.column.getCanSort() ? (
                        <button type="button" onClick={header.column.getToggleSortingHandler()} className="inline-flex items-center gap-1 hover:underline">
                          {flexRender(header.column.columnDef.header, header.getContext())}
                          <span aria-hidden="true">{sorted === "asc" ? "▲" : sorted === "desc" ? "▼" : "↕"}</span>
                        </button>
                      ) : (
                        flexRender(header.column.columnDef.header, header.getContext())
                      )}
                    </th>
                  );
                })}
              </tr>
            ))}
          </thead>
          <tbody className="relative grid" style={{ height: virtualizer.getTotalSize() }}>
            {items.map((item) => {
              const row = rows[item.index]!;
              return (
                <tr
                  key={row.id}
                  aria-rowindex={item.index + 2}
                  className={cn(GRID, "absolute w-full items-center border-t border-line/30")}
                  style={{ height: ROW_HEIGHT, transform: `translateY(${item.start}px)` }}
                >
                  {row.getVisibleCells().map((cell) => (
                    <td key={cell.id} className="truncate px-3">
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
        {!query.isPending && data.length === 0 && <p className="p-6 text-center text-ink-muted">{t("empty")}</p>}
        {(query.isPending || isFetchingNextPage) && (
          <div className="p-4 text-center"><Spinner label={t("loading")} /></div>
        )}
      </div>
    </div>
  );
}
