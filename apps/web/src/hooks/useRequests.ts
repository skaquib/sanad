"use client";

import { useInfiniteQuery } from "@tanstack/react-query";
import { browserApi } from "@/lib/api/browser";
import { unwrap } from "@/lib/api/errors";
import type { Priority, Status } from "@/lib/api/types";

export interface RequestFilters {
  q: string;
  status: Status | "";
  priority: Priority | "";
}

export const requestKeys = {
  all: ["requests"] as const,
  list: (f: RequestFilters) => ["requests", "list", f] as const,
  detail: (id: string) => ["requests", "detail", id] as const,
};

/** Cursor-paginated list. Each "page" is one API call; pages are concatenated for the table. */
export function useRequests(filters: RequestFilters) {
  return useInfiniteQuery({
    queryKey: requestKeys.list(filters),
    initialPageParam: undefined as string | undefined,
    queryFn: async ({ pageParam, signal }) =>
      unwrap(
        await browserApi.GET("/api/v1/requests", {
          params: {
            query: {
              limit: 100,
              cursor: pageParam,
              q: filters.q || undefined,
              status: filters.status ? [filters.status] : undefined,
              priority: filters.priority ? [filters.priority] : undefined,
            },
          },
          signal, // typing fast cancels the previous in-flight request
        }),
      ),
    getNextPageParam: (last) => last.next_cursor ?? undefined,
  });
}
