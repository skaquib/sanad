import { test as setup } from "@playwright/test";

export const STORAGE_STATE = "e2e/.auth/user.json";

/**
 * Logs in ONCE through the real Keycloak page and saves the session cookie. Every other test
 * starts already signed in, so the suite stays fast.
 * Locally with SANAD_WEB_AUTH_MODE=dev there's no login: leave E2E_USERNAME unset.
 */
setup("authenticate", async ({ page }) => {
  const username = process.env.E2E_USERNAME;
  if (username) {
    await page.goto("/en/signin");
    await page.getByRole("button", { name: "Sign in" }).click();
    await page.locator("#username").fill(username);
    await page.locator("#password").fill(process.env.E2E_PASSWORD ?? "");
    await page.locator("#kc-login").click();
    await page.waitForURL(/\/en$/);
  }
  await page.context().storageState({ path: STORAGE_STATE });
});
