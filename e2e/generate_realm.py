"""Generate the Keycloak test realm JSON with 100 pre-baked users.

Run:  python3 e2e/generate_realm.py
Output: keycloak/fadrill-realm-test.json
"""

import json
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUTPUT_PATH = os.path.join(PROJECT_ROOT, "keycloak", "fadrill-realm-test.json")

PASSWORD = "Test1234!"

# User distribution: 10 admins, 45 operators, 45 supervisors
USER_SPECS = (
    [{"username": f"test_admin_{i:03d}", "role": "admin"} for i in range(1, 11)]
    + [{"username": f"test_operator_{i:03d}", "role": "operator"} for i in range(1, 46)]
    + [{"username": f"test_supervisor_{i:03d}", "role": "supervisor"} for i in range(1, 46)]
)


def build_user(spec: dict) -> dict:
    username = spec["username"]
    return {
        "username": username,
        "email": f"{username}@test.fadrill.local",
        "enabled": True,
        "firstName": spec["role"].capitalize(),
        "lastName": username.split("_", 1)[1].replace("_", " ").title(),
        "credentials": [
            {"type": "password", "value": PASSWORD, "temporary": False}
        ],
        "realmRoles": [spec["role"]],
    }


def main():
    # Base admin user (same as production realm)
    admin_user = {
        "username": "admin",
        "email": "admin@fadrill.local",
        "enabled": True,
        "firstName": "Admin",
        "lastName": "User",
        "credentials": [
            {"type": "password", "value": "admin", "temporary": False}
        ],
        "realmRoles": ["admin"],
    }

    test_users = [build_user(spec) for spec in USER_SPECS]

    realm = {
        "realm": "fadrill",
        "enabled": True,
        "roles": {
            "realm": [
                {"name": "admin", "description": "Administrator"},
                {"name": "operator", "description": "Operator"},
                {"name": "supervisor", "description": "Supervisor"},
            ]
        },
        "clients": [
            {
                "clientId": "fadrill-app",
                "protocol": "openid-connect",
                "enabled": True,
                "publicClient": True,
                "directAccessGrantsEnabled": True,
                "standardFlowEnabled": True,
                "fullScopeAllowed": True,
                "redirectUris": [
                    "http://localhost:5173/*",
                    "http://localhost:5174/*",
                    "http://localhost:8000/*",
                    "http://localhost:8001/*",
                    "http://localhost:8002/*",
                    "http://localhost:3000/*",
                    "http://dashboard-test/*",
                    "http://dashboard-test:80/*",
                ],
                "webOrigins": [
                    "http://localhost:5173",
                    "http://localhost:5174",
                    "http://localhost:8000",
                    "http://localhost:8001",
                    "http://localhost:8002",
                    "http://localhost:3000",
                    "http://dashboard-test",
                    "http://dashboard-test:80",
                ],
                "protocolMappers": [
                    {
                        "name": "audience-mapper",
                        "protocol": "openid-connect",
                        "protocolMapper": "oidc-audience-mapper",
                        "config": {
                            "included.client.audience": "fadrill-app",
                            "id.token.claim": "true",
                            "access.token.claim": "true",
                            "introspection.token.claim": "true",
                        },
                    }
                ],
            }
        ],
        "users": [admin_user] + test_users,
    }

    with open(OUTPUT_PATH, "w") as f:
        json.dump(realm, f, indent=2)
        f.write("\n")

    print(f"Generated {OUTPUT_PATH} with {len(realm['users'])} users")


if __name__ == "__main__":
    main()
