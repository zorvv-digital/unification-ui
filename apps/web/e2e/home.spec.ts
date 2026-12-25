import { expect, test } from "@playwright/test";

test("home page shows that the API and database work", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("API: ok · Database: ok")).toBeVisible();
});
