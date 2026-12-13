import { getTranslations, setRequestLocale } from "next-intl/server";
import { CreateRequestForm } from "@/components/CreateRequestForm";

export async function generateMetadata() {
  const t = await getTranslations("create");
  return { title: t("title") };
}

export default async function NewRequestPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("create");
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">{t("title")}</h1>
      <CreateRequestForm />
    </div>
  );
}
