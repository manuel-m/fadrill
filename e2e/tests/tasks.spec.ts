import { test, expect } from "../lib/fixtures";
import { getAccessToken } from "../lib/token-helper";
import { API_BASE } from "../playwright.config";

test.describe("Tasks list", () => {
  test("displays tasks after login", async ({ page }) => {
    await page.goto("/", { waitUntil: "commit" });

    // Verify the app loaded and user is authenticated
    await expect(page.locator("body")).not.toContainText("Unable to authenticate", { timeout: 15_000 });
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
