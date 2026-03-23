import { test as setup, expect } from "@playwright/test";

const KEYCLOAK_URL = process.env.KEYCLOAK_URL ?? "http://localhost:8181";

const users = [
  { username: "admin", password: "admin", file: ".auth/admin.json" },
  {
    username: "test_operator_001",
    password: "Test1234!",
    file: ".auth/operator.json",
  },
  {
    username: "test_supervisor_001",
    password: "Test1234!",
    file: ".auth/supervisor.json",
  },
];

for (const user of users) {
  setup(`authenticate as ${user.username}`, async ({ page }) => {
    // Navigate to the app — keycloak-js redirects to Keycloak login
    await page.goto("/");

    // Wait for Keycloak login form
    await page.waitForURL(new RegExp(`${KEYCLOAK_URL.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}.*`));

    // Fill Keycloak login form
    await page.fill("#username", user.username);
    await page.fill("#password", user.password);
    await page.click("#kc-login");

    // Wait for redirect back to the app
    await page.waitForURL(/.*localhost:5174.*/);

    // Wait for the app to finish initializing
    await page.waitForLoadState("networkidle");

    // Save storage state (captures Keycloak session cookies)
    await page.context().storageState({ path: user.file });
  });
}
