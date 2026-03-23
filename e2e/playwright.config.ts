import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: "html",

  globalSetup: require.resolve("./global-setup"),

  use: {
    baseURL: process.env.BASE_URL ?? "http://localhost:5174",
    trace: "on-first-retry",
  },

  projects: [
    { name: "setup", testMatch: /.*\.setup\.ts/ },

    {
      name: "admin",
      use: {
        ...devices["Desktop Chrome"],
        storageState: ".auth/admin.json",
      },
      dependencies: ["setup"],
    },
    {
      name: "operator",
      use: {
        ...devices["Desktop Chrome"],
        storageState: ".auth/operator.json",
      },
      dependencies: ["setup"],
    },
    {
      name: "supervisor",
      use: {
        ...devices["Desktop Chrome"],
        storageState: ".auth/supervisor.json",
      },
      dependencies: ["setup"],
    },
  ],
});
