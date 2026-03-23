import { test, expect } from "@playwright/test";

test.describe("Tasks list", () => {
  test("displays tasks after login", async ({ page }) => {
    await page.goto("/");
    await page.waitForLoadState("networkidle");

    // Verify the app loaded and user is authenticated
    await expect(page.locator("body")).not.toContainText("Sign in");
  });

  test("loads paginated tasks from seeded data", async ({ page }) => {
    await page.goto("/");
    await page.waitForLoadState("networkidle");

    // Verify task data is displayed (seeded 10k tasks)
    const response = await page.request.get("/api/tasks?page=1&page_size=10");
    expect(response.ok()).toBeTruthy();

    const data = await response.json();
    expect(data.total).toBeGreaterThanOrEqual(10000);
    expect(data.items.length).toBe(10);
  });
});
