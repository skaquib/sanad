import { expect, test } from "@playwright/test";

/** The critical user journey: create a request, find it, move it through the workflow. */
test("create → open → assign a request", async ({ page }) => {
  const title = `E2E streetlight ${Date.now()}`;

  await page.goto("/en/requests/new");
  await page.getByLabel(/Title/).fill(title);
  await page.getByLabel("Category").selectOption("maintenance");
  await page.getByLabel("Priority").selectOption("high");
  await page.getByLabel(/Your name/).fill("E2E Tester");
  await page.getByLabel(/Email/).fill("e2e@example.ae");
  await page.getByRole("button", { name: "Submit request" }).click();

  // Lands on the detail page of the new request.
  await expect(page.getByRole("heading", { level: 1, name: title })).toBeVisible();
  await expect(page.getByText("New", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: "Move to Assigned" }).click();
  await expect(page.getByRole("button", { name: "Move to In progress" })).toBeVisible();
  await expect(page.getByText("request.status_changed")).toBeVisible();
});

test("form shows accessible errors when submitted empty", async ({ page }) => {
  await page.goto("/en/requests/new");
  await page.getByRole("button", { name: "Submit request" }).click();
  const summary = page.getByRole("alert").first();
  await expect(summary).toBeFocused();
  await expect(page.getByLabel(/Title/)).toHaveAttribute("aria-invalid", "true");
});

test("search filters the requests table", async ({ page }) => {
  await page.goto("/en/requests");
  await page.getByLabel("Search by reference or title").fill("SR-");
  await expect(page.getByText(/requests? loaded/)).toBeVisible();
  await expect(page.locator("tbody tr").first()).toBeVisible();
});
