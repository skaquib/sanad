import type { ReactNode } from "react";
import { cn } from "./cn";

export type Tone = "neutral" | "info" | "success" | "warning" | "danger" | "brand";

const tones: Record<Tone, string> = {
  neutral: "bg-canvas text-ink border-line",
  info: "bg-info-50 text-info-800 border-info-800/30",
  success: "bg-success-50 text-success-800 border-success-800/30",
  warning: "bg-warning-50 text-warning-800 border-warning-800/30",
  danger: "bg-danger-50 text-danger-700 border-danger-700/30",
  brand: "bg-brand-50 text-brand-800 border-brand-700/30",
};

export interface BadgeProps {
  tone?: Tone;
  children: ReactNode;
  className?: string;
}

/**
 * Status pill. Never rely on colour alone (WCAG 1.4.1): the text always names the state.
 */
export function Badge({ tone = "neutral", children, className }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium whitespace-nowrap",
        tones[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}
