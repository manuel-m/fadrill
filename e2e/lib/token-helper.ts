const KEYCLOAK_URL = process.env.KEYCLOAK_URL ?? "http://localhost:8181";
const REALM = "fadrill";
const CLIENT_ID = "fadrill-app";

/**
 * Get an access token for a user via Direct Access Grants (password grant).
 * Useful for API-level testing with many different users.
 */
export async function getAccessToken(
  username: string,
  password: string,
): Promise<string> {
  const tokenUrl = `${KEYCLOAK_URL}/realms/${REALM}/protocol/openid-connect/token`;

  const response = await fetch(tokenUrl, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      grant_type: "password",
      client_id: CLIENT_ID,
      username,
      password,
    }),
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(
      `Failed to get token for ${username}: ${response.status} ${text}`,
    );
  }

  const data = await response.json();
  return data.access_token;
}
