import { Button, Card } from "@sanad/ui";
import { getTranslations } from "next-intl/server";
import { signIn } from "@/auth";

export default async function SignInPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  const t = await getTranslations("app");

  return (
    <main id="main" className="grid min-h-screen place-items-center p-4">
      <Card className="w-full max-w-sm space-y-4 text-center">
        <h1 className="text-2xl font-bold text-brand-700">{t("name")}</h1>
        <p className="text-sm text-ink-muted">{t("signInPrompt")}</p>
        <form
          action={async () => {
            "use server";
            await signIn("keycloak", { redirectTo: `/${locale}` });
          }}
        >
          <Button type="submit" className="w-full">
            {t("signIn")}
          </Button>
        </form>
      </Card>
    </main>
  );
}
