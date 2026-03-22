from __future__ import annotations

from pydantic_settings import BaseSettings

_settings: Settings | None = None


class Settings(BaseSettings):
    mongodb_url: str = "mongodb://admin:secret@localhost:27017"
    database_name: str = "training"

    model_config = {"env_prefix": "APP_"}


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def clear_settings() -> None:
    global _settings
    _settings = None
