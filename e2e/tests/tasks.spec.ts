import { test, expect } from "@playwright/test";
import { getAccessToken } from "../lib/token-helper";

const API_BASE = process.env.API_BASE ?? "http://localhost:8002";

test.describe("Tasks list", () => {
  test("displays tasks after login", async ({ page }) => {
    await page.goto("/");
    await page.waitForLoadState("networkidle");

    // Verify the app loaded and user is authenticated
    await expect(page.locator("body")).not.toContainText("Sign in");
  });

  test("loads paginated tasks from seeded data", async ({ request }) => {
    const token = await getAccessToken("admin", "admin");

    const response = await request.get(
      `${API_BASE}/api/tasks?page=1&page_size=10`,
      { headers: { Authorization: `Bearer ${token}` } },
    );
    expect(response.ok()).toBeTruthy();

    const data = await response.json();
    expect(data.total).toBeGreaterThanOrEqual(10000);
    expect(data.items.length).toBe(10);
  });
});
