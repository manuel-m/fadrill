# Authentication

## Executive Summary

Fadrill uses **Keycloak**, an industry-standard identity provider, to manage user authentication and authorization. Users never enter credentials directly into the application — instead, they are redirected to a secure Keycloak login page and returned with a cryptographic token proving their identity.

### How it works in plain terms

1. A user opens the dashboard — the app detects they are not logged in and redirects them to Keycloak
2. The user authenticates on Keycloak's login page
3. Keycloak redirects them back to the dashboard with a secure token
4. Every request the dashboard makes to the backend includes this token
5. The backend verifies the token's signature and checks the user's role before responding

### Roles

| Role | Description | Permissions |
|------|-------------|-------------|
| **admin** | Administrator | Full access — manage tasks and users |
| **operator** | Operator | Create, read, and update tasks |
| **supervisor** | Supervisor | Create, read, and update tasks |

### Key properties

- **No passwords stored in the application** — Keycloak handles all credential management
- **Tokens expire automatically** — the dashboard refreshes them transparently
- **PKCE (S256)** is used to prevent authorization code interception attacks
- **Role-based access control** — each API endpoint enforces the minimum required role

```mermaid
graph LR
    U[User] -->|1. Opens app| D[Dashboard]
    D -->|2. Redirect to login| KC[Keycloak]
    KC -->|3. User authenticates| KC
    KC -->|4. Redirect with token| D
    D -->|5. API call + token| B[Backend]
    B -->|6. Verify token with| KC
    B -->|7. Response| D
```

---

## Technical Reference

### Architecture Overview

```mermaid
graph TB
    subgraph Browser
        React[React App<br>keycloak-js]
    end

    subgraph Infrastructure
        KC[Keycloak<br>:8180]
    end

    subgraph Docker Network
        Nginx[Nginx<br>:80 / Vite :5173]
        API[FastAPI task-service<br>:8000]
    end

    React -- "1 PKCE Auth Code flow" --> KC
    KC -- "2 Access + Refresh tokens" --> React
    React -- "3 Bearer token in header" --> Nginx
    Nginx -- "4 proxy_pass /api/*" --> API
    API -- "5 Fetch JWKS public keys" --> KC
```

### Components

| Component | Technology | Role |
|-----------|-----------|------|
| Identity Provider | Keycloak 26.1 | Issues and manages tokens, stores users and roles |
| Frontend auth | keycloak-js 26.2 | Handles PKCE flow, token storage, automatic refresh |
| Backend auth | PyJWT + JWKS | Validates token signature, issuer, audience, and roles |
| Reverse proxy | Nginx / Vite proxy | Forwards `Authorization` header transparently to backend |

### Configuration

Authentication is configured through environment variables with the `APP_` prefix (backend) and `VITE_` prefix (frontend):

| Variable | Default | Used by |
|----------|---------|---------|
| `APP_KEYCLOAK_URL` | `http://localhost:8180` | Backend — issuer validation |
| `APP_KEYCLOAK_INTERNAL_URL` | *(none)* | Backend — JWKS fetch inside Docker network |
| `APP_KEYCLOAK_REALM` | `fadrill` | Backend — realm identifier |
| `APP_KEYCLOAK_CLIENT_ID` | `fadrill-app` | Backend — audience validation |
| `VITE_KEYCLOAK_URL` | `http://localhost:8180` | Frontend — Keycloak redirect |
| `VITE_KEYCLOAK_REALM` | `fadrill` | Frontend — realm identifier |
| `VITE_KEYCLOAK_CLIENT_ID` | `fadrill-app` | Frontend — PKCE client |

> **Docker networking**: When running in containers, the backend cannot reach Keycloak at `localhost:8180`. Set `APP_KEYCLOAK_INTERNAL_URL=http://keycloak:8080` so JWKS key fetching uses the Docker-internal hostname, while issuer validation still matches the browser-facing URL.

---

### Authentication Flow (detailed)

```mermaid
sequenceDiagram
    participant U as User Browser
    participant R as React App
    participant KC as Keycloak
    participant N as Nginx / Vite Proxy
    participant API as FastAPI Backend

    Note over R: AuthProvider mounts

    R->>KC: 1. Redirect to /auth<br>code_challenge=SHA256(verifier)<br>code_challenge_method=S256
    KC->>U: 2. Show login form
    U->>KC: 3. Submit credentials
    KC->>R: 4. Redirect with authorization code

    R->>KC: 5. Exchange code + code_verifier<br>POST /token
    KC->>KC: 6. Verify SHA256(code_verifier) == code_challenge
    KC->>R: 7. Return access_token + refresh_token

    Note over R: syncToken() sets<br>Authorization header

    R->>N: 8. GET /api/tasks<br>Authorization: Bearer {token}
    N->>API: 9. Proxy request (header preserved)

    API->>KC: 10. Fetch JWKS public keys<br>(cached after first call)
    API->>API: 11. Verify RS256 signature
    API->>API: 12. Check issuer, audience, expiry
    API->>API: 13. Extract realm_access.roles
    API->>API: 14. Enforce RequireRoles if needed

    API->>N: 15. JSON response
    N->>R: 16. Forward response
```

---

### Token Refresh

Tokens have a limited lifetime. The frontend handles renewal automatically:

```mermaid
sequenceDiagram
    participant R as React App
    participant KC as Keycloak

    Note over R: keycloak.onTokenExpired fires

    R->>KC: updateToken(60)<br>using refresh_token
    alt Refresh succeeds
        KC->>R: New access_token
        R->>R: syncToken() — update headers
    else Refresh fails
        R->>KC: keycloak.login()<br>full re-authentication
    end
```

**Key detail**: `updateToken(60)` checks if the token expires within 60 seconds. If so, it uses the refresh token to obtain a new access token from Keycloak without user interaction.

---

### JWT Validation (backend)

When the backend receives a request, the `get_current_user` dependency performs these steps:

```mermaid
flowchart TD
    A[Incoming request] --> B{Authorization<br>header present?}
    B -- No --> Z1[401 Unauthorized]
    B -- Yes --> C[Extract Bearer token]
    C --> D[Fetch signing key from JWKS]
    D -- Key fetch fails --> Z1
    D -- OK --> E[Decode JWT with RS256]
    E -- Expired --> Z2[401 Token has expired]
    E -- Invalid --> Z1
    E -- Valid --> F{Issuer matches<br>keycloak_url/realms/fadrill?}
    F -- No --> Z1
    F -- Yes --> G{Audience contains<br>fadrill-app?}
    G -- No --> Z1
    G -- Yes --> H[Extract sub, username,<br>email, realm_roles]
    H --> I{Route requires<br>specific roles?}
    I -- No --> J[Request proceeds]
    I -- Yes --> K{User has<br>required role?}
    K -- No --> Z3[403 Forbidden]
    K -- Yes --> J
```

**Relevant code**: `service_common/auth.py`

- **Algorithm**: RS256 (asymmetric — backend never holds the private key)
- **JWKS caching**: Keys are fetched once and cached via `PyJWKClient(cache_keys=True)`
- **Issuer**: Validated against `{APP_KEYCLOAK_URL}/realms/{APP_KEYCLOAK_REALM}`
- **Audience**: Validated against `APP_KEYCLOAK_CLIENT_ID` (requires audience mapper in Keycloak)

---

### Role-Based Access Control

The `RequireRoles` dependency checks if the user's `realm_roles` (extracted from the JWT's `realm_access.roles` claim) intersect with the required roles.

```mermaid
flowchart LR
    subgraph "Any authenticated user"
        T1[GET /api/tasks]
        T2[POST /api/tasks]
        T3[PATCH /api/tasks/:id]
        T4[GET /api/tasks/:id]
    end

    subgraph "Admin only"
        T5[DELETE /api/tasks/:id]
        U1[GET /api/users]
        U2[GET /api/users/:id]
        U3[POST /api/users]
        U4[PATCH /api/users/:id]
        U5[DELETE /api/users/:id]
    end
```

**Implementation pattern** in route handlers:

```python
# Any authenticated user
@router.get("/tasks")
def read_tasks(user: CurrentUser, ...):

# Admin only
@router.delete("/tasks/{public_id}")
def task_delete(user: TokenPayload = RequireRoles("admin"), ...):
```

---

### Keycloak Client Configuration

The `fadrill-app` client is configured in `keycloak/fadrill-realm.json` and imported on first Keycloak startup.

| Setting | Value | Purpose |
|---------|-------|---------|
| `publicClient` | `true` | No client secret — suitable for browser apps |
| `standardFlowEnabled` | `true` | Authorization Code flow (with PKCE) |
| `directAccessGrantsEnabled` | `true` | Password grant for testing/Swagger |
| `fullScopeAllowed` | `true` | All realm roles included in token |
| `protocolMappers` | audience-mapper | Adds `fadrill-app` to the `aud` claim |

**Allowed redirect URIs**: `localhost:5173` (Vite dev), `localhost:8000` (backend), `localhost:8001` (alternate), `localhost:3000` (Docker dashboard).

---

### Swagger UI Integration

FastAPI's built-in Swagger UI (`/docs`) is configured for OAuth2 login via Keycloak, allowing developers to authenticate and test protected endpoints directly from the browser.

**Configuration** in `task_service/main.py`:

```python
app = FastAPI(
    swagger_ui_init_oauth={
        "clientId": settings.keycloak_client_id,
        "usePkceWithAuthorizationCodeGrant": True,
    },
)
```

The OAuth2 scheme is built dynamically from the Keycloak settings, pointing Swagger UI to the correct authorization and token endpoints:

- **Authorization URL**: `{keycloak_url}/realms/fadrill/protocol/openid-connect/auth`
- **Token URL**: `{keycloak_url}/realms/fadrill/protocol/openid-connect/token`

To authenticate in Swagger UI:

1. Open `/docs` in the browser
2. Click the **Authorize** button
3. The `fadrill-app` client ID is pre-filled — click **Authorize**
4. You are redirected to Keycloak to log in
5. After login, Swagger UI stores the access token and includes it in all subsequent requests

> **Note**: This works because `directAccessGrantsEnabled: true` on the Keycloak client, and `http://localhost:8000/*` is in the allowed redirect URIs.

---

### Keycloak Realm Configuration (detailed)

The realm is defined in `keycloak/fadrill-realm.json` and auto-imported on first Keycloak startup.

#### Realm

| Setting | Value |
|---------|-------|
| Realm name | `fadrill` |
| Enabled | `true` |

#### Client (`fadrill-app`)

| Setting | Value | Purpose |
|---------|-------|---------|
| `protocol` | `openid-connect` | Standard OIDC protocol |
| `publicClient` | `true` | No client secret — suitable for browser apps |
| `standardFlowEnabled` | `true` | Authorization Code flow (with PKCE) |
| `directAccessGrantsEnabled` | `true` | Resource Owner Password grant for testing/Swagger |
| `fullScopeAllowed` | `true` | All realm roles included in token |

#### Redirect URIs

| URI | Environment |
|-----|-------------|
| `http://localhost:5173/*` | Vite dev server |
| `http://localhost:8000/*` | Backend (Swagger OAuth redirect) |
| `http://localhost:8001/*` | Alternate backend port |
| `http://localhost:3000/*` | Docker dashboard |

#### Web Origins (CORS)

Keycloak allows CORS requests from: `http://localhost:5173`, `http://localhost:8000`, `http://localhost:8001`, `http://localhost:3000`.

> The backend does not configure CORS middleware itself — Keycloak's `webOrigins` setting controls which origins can make cross-origin requests to the Keycloak token and auth endpoints.

#### Audience Mapper

By default, Keycloak does not include the client ID in the JWT `aud` claim. The `audience-mapper` protocol mapper is added to fix this:

```json
{
  "name": "audience-mapper",
  "protocol": "openid-connect",
  "protocolMapper": "oidc-audience-mapper",
  "config": {
    "included.client.audience": "fadrill-app",
    "id.token.claim": "true",
    "access.token.claim": "true",
    "introspection.token.claim": "true"
  }
}
```

This ensures the backend can validate `aud == "fadrill-app"` in the JWT. Without this mapper, audience verification would reject all tokens.

#### Seed User

A default admin user is created for development:

| Field | Value |
|-------|-------|
| Username | `admin` |
| Email | `admin@fadrill.local` |
| Password | `admin` |
| Temporary password | `false` |
| Role | `admin` |

---

### Security Considerations

#### Strengths

- **Asymmetric signatures (RS256)** — the backend verifies tokens using Keycloak's public key (fetched via JWKS). The private signing key never leaves Keycloak.
- **PKCE S256** — prevents authorization code interception attacks. Both the frontend (`pkceMethod: "S256"`) and Swagger UI (`usePkceWithAuthorizationCodeGrant: true`) use PKCE.
- **Audience verification** — tokens are validated against `fadrill-app`, ensuring tokens issued for other clients on the same Keycloak realm are rejected.
- **Automatic token refresh** — `keycloak.onTokenExpired` triggers a silent refresh via the refresh token, with a fallback to full re-authentication if the refresh token has also expired.
- **No application-stored passwords** — all credential management is delegated to Keycloak.
- **Role-based endpoint protection** — `RequireRoles` enforces authorization at the route handler level.

#### Things to be aware of

- **Token storage**: keycloak-js stores tokens in browser memory (sessionStorage by default). This is the standard approach for public OIDC clients but means tokens are accessible to JavaScript running on the page.
- **Seed credentials**: the dev realm ships with `admin/admin` credentials. These should not be used in production — either rotate them or use a separate realm export.
- **No HTTPS in dev**: the local Docker setup runs over plain HTTP. In production, all traffic (especially Keycloak redirects and API calls carrying Bearer tokens) must use HTTPS.
- **`directAccessGrantsEnabled`**: the Resource Owner Password grant is enabled for Swagger testing convenience. Consider disabling it in production as it bypasses the browser-based PKCE flow.
- **No security headers at proxy level**: the Nginx config does not set headers like `Content-Security-Policy`, `X-Frame-Options`, or `X-Content-Type-Options`. Consider adding them for production deployments.

#### Past issues

| Issue | Commit | Impact |
|-------|--------|--------|
| JWT audience verification disabled (`verify_aud: False`) | `a18587f` | Any JWT from the Keycloak instance was accepted, even if issued for a different client. Fixed by enabling `verify_aud: True` and adding the audience mapper. |

---

### Key Files Reference

| File | Purpose |
|------|---------|
| `keycloak/fadrill-realm.json` | Realm, roles, client, audience mapper, seed user |
| `frontend/.../auth/keycloak.ts` | Keycloak instance creation, `syncToken()` |
| `frontend/.../auth/AuthProvider.tsx` | React context, PKCE init, token refresh |
| `backend/.../service_common/config.py` | Keycloak URL and client settings |
| `backend/.../service_common/auth.py` | JWT decode, JWKS, `CurrentUser`, `RequireRoles` |
| `backend/.../task_service/main.py` | Swagger UI OAuth configuration |
| `frontend/.../nginx.conf` | Production proxy (preserves auth headers) |
| `frontend/.../vite.config.ts` | Dev proxy (preserves auth headers) |
