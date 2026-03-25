import {
  createContext,
  useContext,
  useEffect,
  useState,
  useCallback,
  type ReactNode,
} from "react";
import type Keycloak from "keycloak-js";
import keycloak, { syncToken } from "./keycloak";

interface AuthContext {
  keycloak: Keycloak;
  authenticated: boolean;
  token: string | undefined;
  username: string | undefined;
  roles: string[];
  logout: () => void;
}

const AuthContext = createContext<AuthContext | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [authenticated, setAuthenticated] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    keycloak
      .init({ onLoad: "login-required", pkceMethod: "S256", checkLoginIframe: false })
      .then((auth) => {
        syncToken();
        setAuthenticated(auth);
        setLoading(false);
      })
      .catch((err) => {
        console.error("Keycloak init failed", err);
        setLoading(false);
      });

    keycloak.onTokenExpired = () => {
      keycloak.updateToken(60).then(() => {
        syncToken();
      }).catch(() => {
        keycloak.login();
      });
    };
  }, []);

  const logout = useCallback(() => {
    keycloak.logout({ redirectUri: window.location.origin });
  }, []);

  if (loading) {
    return <div style={{ padding: "2rem" }}>Loading…</div>;
  }

  if (!authenticated) {
    return <div style={{ padding: "2rem" }}>Unable to authenticate.</div>;
  }

  const roles = keycloak.realmAccess?.roles ?? [];

  return (
    <AuthContext.Provider
      value={{
        keycloak,
        authenticated,
        token: keycloak.token,
        username: keycloak.tokenParsed?.preferred_username,
        roles,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContext {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
