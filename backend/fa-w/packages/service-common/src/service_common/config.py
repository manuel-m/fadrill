from __future__ import annotations

from pydantic_settings import BaseSettings

_settings: Settings | None = None


class Settings(BaseSettings):
    mongodb_url: str = "mongodb://admin:secret@localhost:27017"
    database_name: str = "training"

    keycloak_url: str = "http://localhost:8180"
    keycloak_internal_url: str | None = None
    keycloak_realm: str = "fadrill"
    keycloak_client_id: str = "fadrill-app"

    model_config = {"env_prefix": "APP_"}

    @property
    def keycloak_issuer(self) -> str:
        """Issuer as seen by the browser (used for token validation)."""
        return f"{self.keycloak_url}/realms/{self.keycloak_realm}"

    @property
    def keycloak_jwks_url(self) -> str:
        """JWKS endpoint — uses internal URL if set (Docker networking)."""
        base = self.keycloak_internal_url or self.keycloak_url
        return f"{base}/realms/{self.keycloak_realm}/protocol/openid-connect/certs"

    @property
    def keycloak_authorization_url(self) -> str:
        return f"{self.keycloak_issuer}/protocol/openid-connect/auth"

    @property
    def keycloak_token_url(self) -> str:
        return f"{self.keycloak_issuer}/protocol/openid-connect/token"


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def clear_settings() -> None:
    global _settings
    _settings = None
