import { defineConfig, devices } from "@playwright/test";

const KEYCLOAK_URL = process.env.KEYCLOAK_URL ?? "http://localhost:8181";
const API_BASE = process.env.API_BASE ?? "http://localhost:8002";
const BASE_URL = process.env.BASE_URL ?? "http://localhost:5174";

export default defineConfig({
  testDir: "./tests",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: "html",

  globalSetup: "./global-setup.ts",

  use: {
    baseURL: BASE_URL,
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

export { KEYCLOAK_URL, API_BASE, BASE_URL };
