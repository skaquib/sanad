import type { ReactNode } from "react";
import { auth } from "@/auth";
import { AppShell } from "@/components/AppShell";
import { redirect } from "@/i18n/navigation";
import { isDevAuth } from "@/lib/server-auth";

/** Every page in the (app) group requires a signed-in user. */
export default async function AuthenticatedLayout({
  children,
  params,
}: {
  children: ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  if (!isDevAuth()) {
    const session = await auth();
    if (!session || session.error) redirect({ href: "/signin", locale });
  }
  return <AppShell locale={locale}>{children}</AppShell>;
}
