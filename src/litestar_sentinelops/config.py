"""Typed application configuration for SentinelOps (Phase 1.2)."""

from enum import StrEnum
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings


class Environment(StrEnum):
    """Supported runtime deployment environments.

    TODO (Phase 1.2): Define DEVELOPMENT, TESTING, and PRODUCTION members.
    """


type LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    """Immutable application settings loaded from environment variables and `.env`.

    TODO (Phase 1.2):
    - Configure `model_config = SettingsConfigDict(...)` with `SENTINELOPS_` prefix,
      `.env` loading, `extra="ignore"`, `frozen=True`, and `populate_by_name=True`.
    - Declare validated fields: `env`, `app_name`, `log_level`, `window_seconds`,
      `gemini_model`, and `google_api_key` (`SecretStr | None` with `AliasChoices`).
    """


@lru_cache(maxsize=1)
def load_settings() -> Settings:
    """Return a cached `Settings` instance for default CLI application startup."""
    raise NotImplementedError
