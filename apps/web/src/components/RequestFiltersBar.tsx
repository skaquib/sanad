"use client";

import { SelectField, TextField } from "@sanad/ui";
import { useTranslations } from "next-intl";
import type { RequestFilters } from "@/hooks/useRequests";
import { PRIORITIES, STATUSES, type Priority, type Status } from "@/lib/api/types";

export function RequestFiltersBar({
  value,
  onChange,
}: {
  value: RequestFilters;
  onChange: (next: RequestFilters) => void;
}) {
  const t = useTranslations();
  return (
    <div role="search" className="grid gap-3 sm:grid-cols-[2fr_1fr_1fr]">
      <TextField
        label={t("requests.search")}
        type="search"
        value={value.q}
        onChange={(e) => onChange({ ...value, q: e.target.value })}
      />
      <SelectField
        label={t("requests.filterStatus")}
        value={value.status}
        onChange={(e) => onChange({ ...value, status: e.target.value as Status | "" })}
        options={[
          { value: "", label: t("requests.all") },
          ...STATUSES.map((s) => ({ value: s, label: t(`status.${s}`) })),
        ]}
      />
      <SelectField
        label={t("requests.filterPriority")}
        value={value.priority}
        onChange={(e) => onChange({ ...value, priority: e.target.value as Priority | "" })}
        options={[
          { value: "", label: t("requests.all") },
          ...PRIORITIES.map((p) => ({ value: p, label: t(`priority.${p}`) })),
        ]}
      />
    </div>
  );
}
