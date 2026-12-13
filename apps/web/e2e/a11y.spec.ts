import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

/** Automated WCAG 2.1 AA scan of every main page, in BOTH languages. */
const PAGES = ["/", "/requests", "/requests/new"];

for (const locale of ["en", "ar"]) {
  for (const path of PAGES) {
    test(`no WCAG A/AA violations: /${locale}${path}`, async ({ page }) => {
      await page.goto(`/${locale}${path}`);
      await page.waitForLoadState("networkidle");
      const results = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
        .analyze();
      // Print readable details when it fails, so the PR author knows what to fix.
      const summary = results.violations.map((v) => `${v.id} (${v.impact}): ${v.nodes.length} node(s)`);
      expect(summary, summary.join("\n")).toEqual([]);
    });
  }
}

test("skip link is the first Tab stop and moves focus to main", async ({ page }) => {
  await page.goto("/en/requests");
  await page.keyboard.press("Tab");
  const skip = page.getByRole("link", { name: "Skip to main content" });
  await expect(skip).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.locator("main#main")).toBeFocused();
});

test("Arabic pages are right-to-left with the correct lang", async ({ page }) => {
  await page.goto("/ar");
  await expect(page.locator("html")).toHaveAttribute("dir", "rtl");
  await expect(page.locator("html")).toHaveAttribute("lang", "ar");
});
