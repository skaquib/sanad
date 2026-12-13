import type { HTMLAttributes, ReactNode } from "react";
import { cn } from "./cn";

export function Card({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "rounded-[var(--radius-card)] border border-line/40 bg-surface p-4 shadow-sm",
        className,
      )}
      {...props}
    />
  );
}

export interface StatProps {
  label: string;
  value: ReactNode;
  hint?: string;
  tone?: "default" | "danger" | "warning";
}

/** KPI tile. Uses <dl> semantics so screen readers read "label: value". */
export function Stat({ label, value, hint, tone = "default" }: StatProps) {
  const valueColor =
    tone === "danger" ? "text-danger-700" : tone === "warning" ? "text-warning-800" : "text-ink";
  return (
    <Card>
      <dl>
        <dt className="text-sm text-ink-muted">{label}</dt>
        <dd className={cn("mt-1 text-3xl font-semibold tabular-nums", valueColor)}>{value}</dd>
        {hint && <dd className="mt-1 text-xs text-ink-muted">{hint}</dd>}
      </dl>
    </Card>
  );
}
