import { test as setup } from "@playwright/test";
import { writeFileSync } from "fs";
import { KEYCLOAK_URL, BASE_URL } from "../playwright.config";

const REALM = "fadrill";
const CLIENT_ID = "fadrill-app";

async function getTokens(username: string, password: string) {
  const res = await fetch(
    `${KEYCLOAK_URL}/realms/${REALM}/protocol/openid-connect/token`,
    {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({
        grant_type: "password",
        client_id: CLIENT_ID,
        username,
        password,
      }),
    },
  );
  if (!res.ok) throw new Error(`Token request failed for ${username}: ${res.status}`);
  return res.json();
}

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
  setup(`authenticate as ${user.username}`, async () => {
    const tokens = await getTokens(user.username, user.password);

    // Write storageState with tokens in localStorage — no browser needed
    const state = {
      cookies: [],
      origins: [
        {
          origin: BASE_URL,
          localStorage: [
            { name: "e2e_access_token", value: tokens.access_token },
            { name: "e2e_refresh_token", value: tokens.refresh_token },
            { name: "e2e_expires_in", value: String(tokens.expires_in) },
          ],
        },
      ],
    };

    writeFileSync(user.file, JSON.stringify(state));
  });
}
