import { cn } from "./cn";

export interface SpinnerProps {
  size?: "sm" | "md";
  /** Accessible label. Ignored when `decorative`. */
  label?: string;
  /** Purely visual (the parent already communicates the busy state). */
  decorative?: boolean;
}

export function Spinner({ size = "md", label = "Loading", decorative = false }: SpinnerProps) {
  const dims = size === "sm" ? "h-4 w-4" : "h-6 w-6";
  return (
    <span
      role={decorative ? undefined : "status"}
      aria-hidden={decorative || undefined}
      className="inline-flex items-center"
    >
      <span
        className={cn(dims, "animate-spin rounded-full border-2 border-current border-e-transparent")}
      />
      {!decorative && <span className="sr-only">{label}</span>}
    </span>
  );
}
