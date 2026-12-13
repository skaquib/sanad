"use client";

import type { ReactNode } from "react";
import { cn } from "@sanad/ui";
import { Link, usePathname } from "@/i18n/navigation";

export function NavLink({ href, children }: { href: string; children: ReactNode }) {
  const pathname = usePathname();
  const active = href === "/" ? pathname === "/" : pathname === href;
  return (
    <Link
      href={href}
      // aria-current tells screen-reader users which page they're on (not just a colour).
      aria-current={active ? "page" : undefined}
      className={cn(
        "rounded px-3 py-2 text-sm font-medium",
        active ? "bg-brand-50 text-brand-800" : "text-ink-muted hover:text-ink",
      )}
    >
      {children}
    </Link>
  );
}
