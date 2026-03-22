import Keycloak from "keycloak-js";
import { setConfig, getConfig } from "@kubb/plugin-client/clients/fetch";

const keycloak = new Keycloak({
  url: import.meta.env.VITE_KEYCLOAK_URL ?? "http://localhost:8180",
  realm: import.meta.env.VITE_KEYCLOAK_REALM ?? "fadrill",
  clientId: import.meta.env.VITE_KEYCLOAK_CLIENT_ID ?? "fadrill-app",
});

export function syncToken() {
  const token = keycloak.token;
  const prev = getConfig();
  setConfig({
    ...prev,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  });
}

export default keycloak;
