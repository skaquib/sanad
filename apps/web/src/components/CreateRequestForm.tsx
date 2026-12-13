"use client";

import { Button, SelectField, TextAreaField, TextField } from "@sanad/ui";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { useRef, useState, type FormEvent } from "react";
import { requestKeys } from "@/hooks/useRequests";
import { useRouter } from "@/i18n/navigation";
import { browserApi } from "@/lib/api/browser";
import { ApiError, unwrap } from "@/lib/api/errors";
import { CATEGORIES, PRIORITIES, type ServiceRequestCreate } from "@/lib/api/types";
import { validateCreate, type FieldErrors } from "@/lib/validation";

const EMPTY: ServiceRequestCreate = {
  title: "",
  description: "",
  category: "maintenance",
  priority: "medium",
  requester_name: "",
  requester_email: "",
};

export function CreateRequestForm() {
  const t = useTranslations();
  const router = useRouter();
  const queryClient = useQueryClient();
  const [form, setForm] = useState<ServiceRequestCreate>(EMPTY);
  const [errors, setErrors] = useState<FieldErrors>({});
  const summaryRef = useRef<HTMLDivElement>(null);
  // One key per form fill: a double-click or network retry can't create two requests.
  const [idempotencyKey] = useState(() => crypto.randomUUID());

  const mutation = useMutation({
    mutationFn: async (body: ServiceRequestCreate) =>
      unwrap(
        await browserApi.POST("/api/v1/requests", {
          body,
          params: { header: { "Idempotency-Key": idempotencyKey } },
        }),
      ),
    onSuccess: (created) => {
      void queryClient.invalidateQueries({ queryKey: requestKeys.all });
      router.push(`/requests/${created.id}`);
    },
  });

  const set = <K extends keyof ServiceRequestCreate>(key: K, value: ServiceRequestCreate[K]) =>
    setForm((f) => ({ ...f, [key]: value }));

  const message = (key: keyof ServiceRequestCreate) =>
    errors[key] ? t(`create.${errors[key]}`, { min: 3 }) : undefined;

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    const found = validateCreate(form);
    setErrors(found);
    if (Object.keys(found).length > 0) {
      // Move focus to the error summary so keyboard/screen-reader users know what happened.
      requestAnimationFrame(() => summaryRef.current?.focus());
      return;
    }
    mutation.mutate(form);
  }

  const errorCount = Object.keys(errors).length;

  return (
    <form onSubmit={onSubmit} noValidate className="max-w-2xl space-y-4">
      {errorCount > 0 && (
        <div ref={summaryRef} tabIndex={-1} role="alert" className="rounded border border-danger-700 bg-danger-50 p-3 text-sm text-danger-700">
          {t("create.errorSummary", { count: errorCount })}
        </div>
      )}
      {mutation.isError && (
        <div role="alert" className="rounded border border-danger-700 bg-danger-50 p-3 text-sm text-danger-700">
          {t("errors.generic")}
          {mutation.error instanceof ApiError && mutation.error.requestId && (
            <span className="block text-xs">{t("errors.reference", { id: mutation.error.requestId })}</span>
          )}
        </div>
      )}

      <TextField
        label={t("create.fieldTitle")}
        hint={t("create.fieldTitleHint")}
        required
        maxLength={200}
        value={form.title}
        error={message("title")}
        onChange={(e) => set("title", e.target.value)}
      />
      <TextAreaField
        label={t("create.fieldDescription")}
        maxLength={5000}
        value={form.description ?? ""}
        onChange={(e) => set("description", e.target.value)}
      />
      <div className="grid gap-4 sm:grid-cols-2">
        <SelectField
          label={t("create.fieldCategory")}
          value={form.category}
          onChange={(e) => set("category", e.target.value as ServiceRequestCreate["category"])}
          options={CATEGORIES.map((c) => ({ value: c, label: t(`category.${c}`) }))}
        />
        <SelectField
          label={t("create.fieldPriority")}
          value={form.priority}
          onChange={(e) => set("priority", e.target.value as ServiceRequestCreate["priority"])}
          options={PRIORITIES.map((p) => ({ value: p, label: t(`priority.${p}`) }))}
        />
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <TextField
          label={t("create.fieldName")}
          required
          autoComplete="name"
          value={form.requester_name}
          error={message("requester_name")}
          onChange={(e) => set("requester_name", e.target.value)}
        />
        <TextField
          label={t("create.fieldEmail")}
          required
          type="email"
          autoComplete="email"
          dir="ltr" /* emails are always left-to-right, even in Arabic UI */
          value={form.requester_email}
          error={message("requester_email")}
          onChange={(e) => set("requester_email", e.target.value)}
        />
      </div>
      <Button type="submit" loading={mutation.isPending}>
        {t("create.submit")}
      </Button>
    </form>
  );
}
