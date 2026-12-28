"""Typed application configuration for SentinelOps (Phase 1.2)."""

from enum import StrEnum, auto
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, AliasChoices
from pydantic_settings import BaseSettings, SettingsConfigDict

type LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Environment(StrEnum):
    """Supported runtime deployment environments.

    (Phase 1.2): Define DEVELOPMENT, TESTING, and PRODUCTION members.
    """
    ENVIRONMENT = auto()
    DEVELOPMENT = auto()
    PRODUCTION = auto()
    TESTING = auto()


class Settings(BaseSettings):
    """Immutable application settings loaded from environment variables and `.env`.

    (Phase 1.2):
    - Configure `model_config = SettingsConfigDict(...)` with `SENTINELOPS_` prefix,
      `.env` loading, `extra="ignore"`, `frozen=True`, and `populate_by_name=True`.
    - Declare validated fields: `env`, `app_name`, `log_level`, `window_seconds`,
      `gemini_model`, and `google_api_key` (`SecretStr | None` with `AliasChoices`).
    """
    model_config = SettingsConfigDict(env_prefix="SENTINELOPS_", env_file=".env", env_file_encoding="utf-8",
                                      extra="ignore", frozen=True, populate_by_name=True)
    env: Environment = Environment.DEVELOPMENT
    app_name: str = Field(default="sentinelops", min_length=5)
    log_level: LogLevel = "INFO"
    window_seconds: int = Field(default=300, gt=0)
    gemini_model: str = Field(default="gemini-4-hydrogen", min_length=1)
    google_api_key: SecretStr | None = Field(default=None, validation_alias=AliasChoices("GOOGLE_API_KEY", "SENTINELOPS_GOOGLE_API_KEY"))
    # Remove print(...) statements here so importing the module stays pure and side-effect free.


@lru_cache(maxsize=1)
def load_settings() -> Settings:
    """Return a cached `Settings` instance for default CLI application startup."""
    return Settings()
