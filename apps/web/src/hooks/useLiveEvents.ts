"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import type { LiveEvent } from "@/lib/api/types";

export type LiveState = "connecting" | "open" | "reconnecting";

/**
 * Subscribes to Server-Sent Events from /bff/api/v1/stream.
 * - EventSource reconnects automatically (the server sends `retry: 5000`).
 * - Each event refreshes dashboard queries, throttled so a burst of 100 events causes
 *   one refetch, not 100.
 */
export function useLiveEvents(maxItems = 20) {
  const queryClient = useQueryClient();
  const [events, setEvents] = useState<LiveEvent[]>([]);
  const [state, setState] = useState<LiveState>("connecting");
  const pending = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    const source = new EventSource("/bff/api/v1/stream");
    source.onopen = () => setState("open");
    source.onerror = () => setState("reconnecting");
    source.addEventListener("request", (message) => {
      const event = JSON.parse((message as MessageEvent<string>).data) as LiveEvent;
      setEvents((prev) => [event, ...prev].slice(0, maxItems));
      if (!pending.current) {
        pending.current = setTimeout(() => {
          pending.current = null;
          void queryClient.invalidateQueries({ queryKey: ["analytics"] });
          void queryClient.invalidateQueries({ queryKey: ["requests"] });
        }, 2000);
      }
    });
    return () => {
      source.close();
      if (pending.current) clearTimeout(pending.current);
    };
  }, [queryClient, maxItems]);

  return { events, state };
}
