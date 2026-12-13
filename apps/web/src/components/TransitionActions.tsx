"use client";

import { Button } from "@sanad/ui";
import { useMutation } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { useRouter } from "@/i18n/navigation";
import { browserApi } from "@/lib/api/browser";
import { ApiError, unwrap } from "@/lib/api/errors";
import type { Status } from "@/lib/api/types";
import { NEXT_STATUSES } from "@/lib/workflow";

export function TransitionActions({ id, status, version }: { id: string; status: Status; version: number }) {
  const t = useTranslations();
  const router = useRouter();
  const [notice, setNotice] = useState<string | null>(null);

  const mutation = useMutation({
    mutationFn: async (to: Status) =>
      unwrap(
        await browserApi.POST("/api/v1/requests/{request_id}/transitions", {
          params: { path: { request_id: id } },
          body: { to_status: to, version },
        }),
      ),
    onSuccess: () => {
      setNotice(null);
      router.refresh(); // re-run the Server Component with fresh data
    },
    onError: (error) => {
      if (error instanceof ApiError && error.status === 409) {
        setNotice(t("detail.conflict")); // optimistic-locking conflict → reload latest
        router.refresh();
      } else if (error instanceof ApiError && error.status === 403) {
        setNotice(t("errors.forbidden"));
      } else {
        setNotice(t("errors.generic"));
      }
    },
  });

  const next = NEXT_STATUSES[status];
  if (next.length === 0) return null;

  return (
    <section aria-labelledby="actions-heading" className="space-y-2">
      <h2 id="actions-heading" className="font-semibold">{t("detail.actions")}</h2>
      <div className="flex flex-wrap gap-2">
        {next.map((to) => (
          <Button
            key={to}
            variant={to === "cancelled" ? "danger" : "secondary"}
            loading={mutation.isPending && mutation.variables === to}
            disabled={mutation.isPending}
            onClick={() => mutation.mutate(to)}
          >
            {t("detail.moveTo", { status: t(`status.${to}`) })}
          </Button>
        ))}
      </div>
      <p aria-live="assertive" className="text-sm text-danger-700">{notice}</p>
    </section>
  );
}
