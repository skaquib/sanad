"use client";

import { Button } from "@sanad/ui";
import { useTranslations } from "next-intl";

/** Error boundary for every page in (app): the shell stays, only the page area shows this. */
export default function PageError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  const t = useTranslations("errors");
  return (
    <div role="alert" className="space-y-3 rounded border border-danger-700 bg-danger-50 p-4 text-danger-700">
      <p>{t("generic")}</p>
      {error.digest && <p className="text-xs">{t("reference", { id: error.digest })}</p>}
      <Button variant="secondary" onClick={reset}>↻</Button>
    </div>
  );
}
