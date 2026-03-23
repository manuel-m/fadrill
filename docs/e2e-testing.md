# E2E Testing with Playwright & Keycloak

## Overview

Fadrill uses **Playwright** for end-to-end testing with a **route interception** strategy to handle Keycloak authentication. This approach avoids browser-based login flows entirely, making tests fast (~12s for 18 tests), reliable, and CI-friendly.

Tests can run in two modes:
- **Host mode** — Playwright runs on the host with a local Vite dev server
- **Docker mode** — Everything runs in containers via `make e2e-docker` (CI-friendly, no local dependencies)

For general authentication architecture, see [authentication.md](./authentication.md).

## Architecture

### Host Mode

```
┌──────────────┐     ┌──────────────────┐     ┌──────────────────┐
│  Playwright  │────▶│  Vite dev server  │     │  keycloak-test   │
│  (host)      │     │  localhost:5174   │     │  localhost:8181   │
│              │     └──────────────────┘     └──────────────────┘
│  Route       │                                       │
│  interception│◀ ─ ─ intercepts all ─ ─ ─ ─ ─ ─ ─ ─ ┘
│              │     Keycloak requests
│              │────▶┌──────────────────┐     ┌──────────────────┐
│              │     │ task-service-test │────▶│    MongoDB        │
└──────────────┘     │  localhost:8002   │     │  training_test   │
                     └──────────────────┘     └──────────────────┘
```

### Docker Mode

```
┌──────────────────────── fadrill network ────────────────────────┐
│                                                                 │
│  ┌──────────────┐     ┌──────────────────┐  ┌────────────────┐ │
│  │  playwright   │────▶│  dashboard-test   │  │ keycloak-test  │ │
│  │  (container)  │     │  nginx:5174       │  │ :8080          │ │
│  │              │     └──────────────────┘  └────────────────┘ │
│  │  Route       │            │                      │          │
│  │  interception│◀ ─ ─ ─ ─ ─│─ ─ intercepts ─ ─ ─ ┘          │
│  │              │            │                                  │
│  │              │────▶┌──────────────────┐  ┌────────────────┐ │
│  │              │     │task-service-test  │─▶│   MongoDB      │ │
│  └──────────────┘     │  :8000           │  │ training_test  │ │
│                       └──────────────────┘  └────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

**Key services:**

| Service | Host Port | Docker Internal | Purpose |
|---------|-----------|-----------------|---------|
| Vite dev server / dashboard-test | 5174 | 5174 | Frontend with test Keycloak URL |
| keycloak-test | 8181 | 8080 | Dedicated Keycloak with 101 pre-baked users |
| task-service-test | 8002 | 8000 | Backend using `training_test` database |
| MongoDB | 27017 | 27017 | Shared instance (from infra compose) |
| playwright | — | — | Runs tests (Docker mode only) |

## Authentication Strategy: Direct Access Grants + Route Interception

### The Problem

Testing a Keycloak-protected SPA with Playwright presents several challenges:

1. **Browser-based login is slow** — each test must navigate to Keycloak, fill credentials, wait for redirect
2. **PKCE S256 requires a secure context** — `crypto.subtle` (used by keycloak-js for PKCE) is only available on `localhost` or HTTPS, not on Docker-internal hostnames like `http://dashboard-test`
3. **keycloak-js stores tokens in memory** — not in localStorage or cookies, so they cannot be injected directly
4. **Nonce validation** — keycloak-js validates the `id_token` nonce, which must match the one generated during the auth redirect

### The Solution

We use a two-phase approach that bypasses the browser login entirely:

#### Phase 1: Token Acquisition (auth.setup.ts)

Real JWT tokens are obtained via **Direct Access Grants** (OAuth2 Resource Owner Password grant) — a direct HTTP POST to Keycloak's token endpoint:

```
POST /realms/fadrill/protocol/openid-connect/token
Content-Type: application/x-www-form-urlencoded

grant_type=password&client_id=fadrill-app&username=admin&password=admin
```

These tokens are stored in Playwright's `storageState` as localStorage entries (not used by keycloak-js directly, but readable by our fixture):

```json
{
  "cookies": [],
  "origins": [{
    "origin": "http://localhost:5174",
    "localStorage": [
      { "name": "e2e_access_token", "value": "<real JWT>" },
      { "name": "e2e_refresh_token", "value": "<real refresh token>" },
      { "name": "e2e_expires_in", "value": "300" }
    ]
  }]
}
```

#### Phase 2: Route Interception (lib/fixtures.ts)

A custom Playwright fixture intercepts **all requests to Keycloak** at the network level:

1. **Auth redirect** (`/protocol/openid-connect/auth`) — Instead of showing the Keycloak login page, returns a `302` redirect back to the app with a fake authorization code and the original state parameter
2. **Token exchange** (`/protocol/openid-connect/token`) — Instead of exchanging the code with Keycloak, returns the real tokens obtained in Phase 1

```
keycloak-js init()
  │
  ├─▶ GET /auth?response_type=code&state=abc...
  │     ◀── 302 redirect_uri?state=abc&code=e2e-fake-code  [INTERCEPTED]
  │
  ├─▶ POST /token  (code=e2e-fake-code)
  │     ◀── 200 { access_token: "<real>", refresh_token: "<real>" }  [INTERCEPTED]
  │
  └─▶ keycloak-js considers itself authenticated ✓
```

#### Key Insight: Omitting id_token

The intercepted token response deliberately **omits `id_token`**. This causes keycloak-js to skip nonce validation — which would otherwise fail because the nonce was generated client-side during the (intercepted) auth redirect, and no real OIDC flow occurred. The `access_token` and `refresh_token` are real and valid for API calls.

### Why Not Other Approaches?

| Approach | Problem |
|----------|---------|
| Browser login in Playwright | Slow, fragile selectors, Keycloak UI changes between versions |
| Injecting tokens into localStorage | keycloak-js reads tokens from memory, not localStorage |
| Test-only auth endpoint | Requires backend changes, diverges from production flow |
| Disabling PKCE for tests | Security regression, different code path than production |

## File Structure

```
e2e/
├── Dockerfile                # Playwright Docker image (uv + pnpm + Chromium)
├── .dockerignore             # Excludes node_modules, .auth, test-results
├── package.json              # @playwright/test dependency
├── playwright.config.ts      # Projects, URLs (env-configurable), globalSetup
├── global-setup.ts           # Seeds MongoDB before all tests
├── nginx-e2e.conf            # Nginx config for dashboard-test container
├── generate_realm.py         # Generates keycloak/fadrill-realm-test.json
├── seed_mongo_tasks.py       # Seeds 10k tasks + 100 users into training_test
├── lib/
│   ├── fixtures.ts           # Custom test fixture with route interception
│   └── token-helper.ts       # Direct Access Grants helper for API tests
├── tests/
│   ├── auth.setup.ts         # Acquires tokens, writes storageState files
│   ├── tasks.spec.ts         # Task list and pagination tests
│   └── auth.spec.ts          # Role-based access control tests
└── .auth/                    # Generated storageState files (gitignored)

docker-compose.e2e.yml        # All e2e services (Keycloak, backend, frontend, Playwright)
keycloak/fadrill-realm-test.json  # Pre-generated realm with 101 users
```

## Playwright Configuration

### Projects

The Playwright config defines 4 projects:

| Project | Purpose | Storage State |
|---------|---------|---------------|
| `setup` | Acquires tokens via Direct Access Grants | — |
| `admin` | Tests as admin role | `.auth/admin.json` |
| `operator` | Tests as operator role | `.auth/operator.json` |
| `supervisor` | Tests as supervisor role | `.auth/supervisor.json` |

All role projects depend on `setup`, which runs first.

### Exported Constants

`playwright.config.ts` exports three constants used across test files. All are configurable via environment variables for Docker mode:

```typescript
const KEYCLOAK_URL = process.env.KEYCLOAK_URL ?? "http://localhost:8181";
const API_BASE = process.env.API_BASE ?? "http://localhost:8002";
const BASE_URL = process.env.BASE_URL ?? "http://localhost:5174";
```

- **KEYCLOAK_URL** — Used by auth.setup.ts and token-helper.ts for Direct Access Grants
- **API_BASE** — Used by API-level tests to call the test backend directly (bypassing Vite proxy)
- **BASE_URL** — Used by fixtures.ts to match storageState origin

In Docker mode, the `playwright` container sets these to Docker-internal hostnames (e.g., `http://keycloak-test:8080`, `http://task-service-test:8000`, `http://dashboard-test:5174`).

## Writing Tests

### UI Tests (with route interception)

Import `test` and `expect` from `../lib/fixtures` — the custom fixture handles Keycloak interception automatically:

```typescript
import { test, expect } from "../lib/fixtures";

test("displays dashboard after login", async ({ page }) => {
  await page.goto("/", { waitUntil: "commit" });
  await expect(page.locator("body")).not.toContainText("Unable to authenticate");
});
```

### API Tests (with Direct Access Grants)

For API-level tests that don't need a browser, use `getAccessToken` to get a real JWT for any user:

```typescript
import { test, expect } from "../lib/fixtures";
import { getAccessToken } from "../lib/token-helper";
import { API_BASE } from "../playwright.config";

test("admin can delete a task", async ({ request }) => {
  const token = await getAccessToken("admin", "admin");

  const res = await request.delete(`${API_BASE}/api/tasks/${taskId}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  expect(res.status()).toBe(204);
});
```

### Multi-User Testing

Any of the 101 pre-seeded Keycloak users can be used in API tests:

```typescript
// 10 admins: test_admin_001 – test_admin_010
const adminToken = await getAccessToken("test_admin_001", "Test1234!");

// 45 operators: test_operator_001 – test_operator_045
const operatorToken = await getAccessToken("test_operator_010", "Test1234!");

// 45 supervisors: test_supervisor_001 – test_supervisor_045
const supervisorToken = await getAccessToken("test_supervisor_020", "Test1234!");

// Original admin user
const token = await getAccessToken("admin", "admin");
```

## Test Data Seeding

### Keycloak Users (generate_realm.py)

Run once, output committed to repo:

```bash
python3 e2e/generate_realm.py
```

Generates `keycloak/fadrill-realm-test.json` with:
- 1 admin user (`admin` / `admin`)
- 10 test admins (`test_admin_001`–`test_admin_010` / `Test1234!`)
- 45 test operators (`test_operator_001`–`test_operator_045` / `Test1234!`)
- 45 test supervisors (`test_supervisor_001`–`test_supervisor_045` / `Test1234!`)

Direct Access Grants are enabled on the `fadrill-app` client.

### MongoDB Data (seed_mongo_tasks.py)

Runs automatically via `globalSetup` before each test run:

- **Database**: `training_test` (isolated from development `training` database)
- **Users collection**: 100 user documents matching Keycloak test users
- **Tasks collection**: 10,000 tasks distributed round-robin across 100 users via `assigned_to`
- **Idempotent**: Drops and recreates collections on each run
- **Batch inserts**: 1,000 documents per batch for performance

## Running Tests

### Docker Mode (Recommended for CI)

Everything runs in containers — no local Node.js, Playwright, or browser install needed:

```bash
# 1. Infrastructure must be running (MongoDB)
docker compose -f docker-compose.infra.yml up -d --wait

# 2. Run all tests in Docker (builds, starts services, runs tests, stops)
make e2e-docker
```

This single command builds and starts all 4 services (`keycloak-test`, `task-service-test`, `dashboard-test`, `playwright`), runs all tests, and exits with the Playwright exit code.

### Host Mode

Useful for development — supports headed mode, UI mode, and the Playwright inspector:

#### Prerequisites

1. Infrastructure must be running (MongoDB):
   ```bash
   docker compose -f docker-compose.infra.yml up -d --wait
   ```

2. Install Playwright and browsers:
   ```bash
   make e2e-setup
   ```

#### Quick Start

```bash
# 1. Start test infrastructure (Keycloak + task-service)
make e2e-up

# 2. Start frontend on test port (separate terminal)
make e2e-frontend

# 3. Run tests (seeds MongoDB automatically)
make e2e
```

### Makefile Targets

| Target | Command | Description |
|--------|---------|-------------|
| `e2e-docker` | `docker compose ... up --exit-code-from playwright` | Run all tests in Docker (CI-friendly) |
| `e2e-setup` | `cd e2e && pnpm install && pnpm exec playwright install chromium` | Install dependencies + browser |
| `e2e-up` | `docker compose -f docker-compose.e2e.yml up --build -d --wait` | Start test Keycloak + backend |
| `e2e-down` | `docker compose -f docker-compose.e2e.yml down` | Stop test infrastructure |
| `e2e-frontend` | `cd frontend/apps/dashboard && VITE_KEYCLOAK_URL=http://localhost:8181 pnpm dev --port 5174` | Start frontend with test Keycloak |
| `e2e` | `cd e2e && pnpm test` | Run all E2E tests (host mode) |
| `e2e-ui` | `cd e2e && pnpm test -- --ui` | Open Playwright UI mode |

### Running Specific Tests (Host Mode)

```bash
cd e2e

# Run a specific test file
pnpm exec playwright test tests/tasks.spec.ts

# Run a specific project (role)
pnpm exec playwright test --project=admin

# Run in headed mode (see the browser)
pnpm exec playwright test --headed

# Run with Playwright inspector
pnpm exec playwright test --debug
```

## Docker Compose (docker-compose.e2e.yml)

The E2E compose file creates 4 services on a shared `fadrill` network (external, created by infra compose):

### keycloak-test

- Image: `quay.io/keycloak/keycloak:26.1`
- Port: `8181:8080` (avoids conflict with dev Keycloak on 8080)
- Imports `keycloak/fadrill-realm-test.json` with all 101 users pre-baked
- `KC_HOSTNAME=http://localhost:8181` — Forces a fixed issuer in JWT tokens regardless of which URL is used to reach Keycloak (host via `localhost:8181` or Docker via `keycloak-test:8080`)
- `KC_HOSTNAME_BACKCHANNEL_DYNAMIC=true` — Allows JWKS and other backchannel requests to use Docker-internal hostnames
- Healthcheck on `/health/ready`

### task-service-test

- Builds from `backend/fa-w` using the task_service Dockerfile
- Port: `8002:8000` (avoids conflict with dev backend on 8000)
- Uses `training_test` database (isolated from dev)
- Environment:
  - `APP_KEYCLOAK_URL=http://localhost:8181` — JWT issuer must match (tokens always issued with this issuer thanks to `KC_HOSTNAME`)
  - `APP_KEYCLOAK_INTERNAL_URL=http://keycloak-test:8080` — JWKS fetch uses Docker-internal hostname

### dashboard-test

- Builds from `frontend/apps/dashboard` using its Dockerfile (production nginx build)
- Build arg `VITE_KEYCLOAK_URL=http://keycloak-test:8080` — Keycloak URL baked into the frontend at build time
- Mounts `e2e/nginx-e2e.conf` to serve on port 5174 and proxy `/api/` to `task-service-test:8000`
- Depends on task-service-test being healthy

### playwright

- Builds from `e2e/` using `e2e/Dockerfile` (based on `mcr.microsoft.com/playwright`, with uv and pnpm)
- Environment overrides `KEYCLOAK_URL`, `API_BASE`, `BASE_URL` to Docker-internal hostnames
- `APP_MONGODB_URL` points to MongoDB on the Docker network for seeding
- Depends on dashboard-test being healthy (which transitively waits for all services)

## Troubleshooting

### "Unable to authenticate" in browser tests

The route interception may not be matching Keycloak URLs. Verify:
1. `KEYCLOAK_URL` in `playwright.config.ts` matches the running Keycloak instance
2. The frontend is started with `VITE_KEYCLOAK_URL=http://localhost:8181`
3. keycloak-test is running: `docker compose -f docker-compose.e2e.yml ps`

### Token request fails in auth.setup.ts

Direct Access Grants must be enabled on the `fadrill-app` client. The test realm JSON has this pre-configured. If using a different realm:
1. Open Keycloak admin console → Clients → `fadrill-app`
2. Enable "Direct Access Grants" in Authentication flow settings

### Tests timeout on `page.goto("/")`

Avoid `waitUntil: "networkidle"` — the Keycloak redirect chain keeps the network active. Use `waitUntil: "commit"` and assert on content instead:

```typescript
await page.goto("/", { waitUntil: "commit" });
await expect(page.locator("h1")).toBeVisible({ timeout: 15_000 });
```

### MongoDB seeding fails

The seed script runs via `uv run --with pymongo`. Ensure:
1. `uv` is installed and on PATH (included in the Playwright Docker image)
2. MongoDB is accessible at `localhost:27017` (host mode) or `mongodb:27017` (Docker mode via `APP_MONGODB_URL`)
3. Run manually to debug: `cd e2e && uv run --with pymongo python seed_mongo_tasks.py`

### API tests get 401

API tests use `API_BASE` (port 8002) to call the test backend directly, not through the Vite proxy. Ensure:
1. The test task-service is running on port 8002
2. You're using `getAccessToken()` to get a valid JWT
3. The token hasn't expired (default TTL: 5 minutes)
