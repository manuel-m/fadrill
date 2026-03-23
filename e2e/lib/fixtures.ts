import { test as base, expect as baseExpect } from "@playwright/test";
import { KEYCLOAK_URL, BASE_URL } from "../playwright.config";

/**
 * Custom test fixture that intercepts Keycloak OIDC routes.
 *
 * Tokens obtained via Direct Access Grants are stored in localStorage
 * by auth.setup.ts. This fixture reads them from the browser context's
 * storageState and sets up route handlers that:
 *
 * 1. Intercept the redirect to Keycloak auth → redirect back with a fake code
 * 2. Intercept the token exchange POST → return the real tokens
 *
 * This means keycloak-js completes its init flow without ever hitting Keycloak,
 * making tests fast and independent of Keycloak availability after setup.
 */
export const test = base.extend({
  page: async ({ page, context }, use) => {
    // Read tokens from the context's storageState (set by auth.setup.ts)
    const state = await context.storageState();
    const origin = state.origins?.find((o) => o.origin === BASE_URL);
    const get = (name: string) =>
      origin?.localStorage?.find((e) => e.name === name)?.value;

    const accessToken = get("e2e_access_token");
    const refreshToken = get("e2e_refresh_token");
    const expiresIn = get("e2e_expires_in") ?? "300";

    if (accessToken) {
      const keycloakPattern = new RegExp(
        `${KEYCLOAK_URL.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}/.*`,
      );

      await page.route(keycloakPattern, async (route) => {
        const url = new URL(route.request().url());

        if (url.pathname.includes("/protocol/openid-connect/auth")) {
          // Keycloak auth redirect → redirect back with fake code + real state
          const routeState = url.searchParams.get("state") ?? "";
          const redirectUri =
            url.searchParams.get("redirect_uri") ?? `${BASE_URL}/`;
          const sep = redirectUri.includes("?") ? "&" : "?";

          await route.fulfill({
            status: 302,
            headers: {
              Location: `${redirectUri}${sep}state=${routeState}&session_state=e2e-session&code=e2e-fake-code`,
            },
          });
        } else if (url.pathname.includes("/protocol/openid-connect/token")) {
          // Token exchange → return real tokens (omit id_token to skip nonce validation)
          await route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify({
              access_token: accessToken,
              refresh_token: refreshToken,
              token_type: "Bearer",
              expires_in: Number(expiresIn),
              scope: "openid",
            }),
          });
        } else {
          await route.continue();
        }
      });
    }

    await use(page);
  },
});

export { baseExpect as expect };
