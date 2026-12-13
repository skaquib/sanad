import { Badge, type Tone } from "@sanad/ui";
import { useTranslations } from "next-intl";
import type { Priority, Status } from "@/lib/api/types";

const STATUS_TONE: Record<Status, Tone> = {
  new: "info",
  assigned: "brand",
  in_progress: "brand",
  on_hold: "warning",
  resolved: "success",
  closed: "neutral",
  cancelled: "neutral",
};

const PRIORITY_TONE: Record<Priority, Tone> = {
  low: "neutral",
  medium: "info",
  high: "warning",
  critical: "danger",
};

export function StatusBadge({ status }: { status: Status }) {
  const t = useTranslations("status");
  return <Badge tone={STATUS_TONE[status]}>{t(status)}</Badge>;
}

export function PriorityBadge({ priority }: { priority: Priority }) {
  const t = useTranslations("priority");
  return <Badge tone={PRIORITY_TONE[priority]}>{t(priority)}</Badge>;
}
