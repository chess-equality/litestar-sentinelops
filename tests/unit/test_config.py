"""Unit tests for `Settings` validation, aliases, masking, and immutability.

What makes these *unit* tests:
- Zero HTTP, zero ASGI lifespan, zero filesystem `.env` reads (`_env_file=None`).
- Intentionally uses NONE of `tests/conftest.py`'s fixtures (`test_settings`,
  `test_app`, `test_client`) because this module tests `Settings(...)`
  construction, env parsing, and validation from scratch.
- Tests touching env vars isolate `os.environ` via pytest's built-in
  `monkeypatch` fixture, which restores changes automatically after each test.
"""

from typing import Any

import pytest
from pydantic import ValidationError

from sentinelops.config import Environment, Settings, load_settings

# All env vars that can affect `Settings` (prefixed app keys + unprefixed alias).
_MANAGED_ENV_VARS = (
    "SENTINELOPS_ENV",
    "SENTINELOPS_APP_NAME",
    "SENTINELOPS_LOG_LEVEL",
    "SENTINELOPS_WINDOW_SECONDS",
    "SENTINELOPS_GEMINI_MODEL",
    "SENTINELOPS_GOOGLE_API_KEY",
    "GOOGLE_API_KEY",
)


def _clear_settings_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Remove all SentinelOps-related env vars for the duration of a test.

    Uses:
    - Built-in pytest `monkeypatch` fixture (passed by the caller test).

    Exercises:
    - Test isolation across `_MANAGED_ENV_VARS` (no production code directly).

    Used by:
    - `tests/unit/test_config.py::test_settings_defaults_when_env_unset`
    - `tests/unit/test_config.py::test_settings_env_overrides_and_secret_masking`
    - `tests/unit/test_config.py::test_load_settings_caches_singleton`
    """
    for key in _MANAGED_ENV_VARS:
        # `raising=False` avoids `KeyError` when a variable is already absent.
        monkeypatch.delenv(key, raising=False)


def test_settings_defaults_when_env_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify default field values when `SENTINELOPS_*` and `GOOGLE_API_KEY` are unset.

    Uses:
    - Built-in pytest `monkeypatch` fixture.
    - Local helper `_clear_settings_env`.
    - Bypasses `conftest.py::test_settings` to verify raw default construction.

    Exercises:
    - `sentinelops.config.Settings` default field values and `Environment.DEVELOPMENT`.
    """
    # Two-layer isolation: clear process env AND skip any local `.env` file on disk.
    _clear_settings_env(monkeypatch)
    settings = Settings(_env_file=None)

    assert settings.env is Environment.DEVELOPMENT
    # `StrEnum` compares equal to its raw string value without `.value`.
    assert settings.env == "development"
    assert settings.app_name == "sentinelops"
    assert settings.log_level == "INFO"
    assert settings.window_seconds == 300
    assert settings.gemini_model == "gemini-4-hydrogen"
    assert settings.google_api_key is None


def test_settings_env_overrides_and_secret_masking(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify env overrides parse cleanly and `SecretStr` masks `GOOGLE_API_KEY` output.

    Uses:
    - Built-in pytest `monkeypatch` fixture (`setenv` / `delenv`).
    - Local helper `_clear_settings_env`.
    - Bypasses `conftest.py::test_settings` to load custom env overrides directly.

    Exercises:
    - `sentinelops.config.Settings` env-prefix coercion (`SENTINELOPS_*`).
    - `AliasChoices` lookup (`GOOGLE_API_KEY` and `SENTINELOPS_GOOGLE_API_KEY`).
    - `pydantic.SecretStr` masking across `str()`, `repr()`, and `model_dump()`.
    """
    _clear_settings_env(monkeypatch)

    # Environment variables are always strings; Pydantic coerces `"60"` -> `60`
    # and `"testing"` -> `Environment.TESTING`.
    monkeypatch.setenv("SENTINELOPS_ENV", "testing")
    monkeypatch.setenv("SENTINELOPS_APP_NAME", "sentinelops-ci")
    monkeypatch.setenv("SENTINELOPS_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("SENTINELOPS_WINDOW_SECONDS", "60")
    monkeypatch.setenv("SENTINELOPS_GEMINI_MODEL", "gemini-4-neon")
    # Unprefixed third-party name resolved via `AliasChoices`.
    monkeypatch.setenv("GOOGLE_API_KEY", "super-secret-key")

    settings = Settings(_env_file=None)

    assert settings.env is Environment.TESTING
    assert settings.app_name == "sentinelops-ci"
    assert settings.log_level == "DEBUG"
    assert settings.window_seconds == 60
    assert settings.gemini_model == "gemini-4-neon"

    # Narrow `SecretStr | None` -> `SecretStr` so `ty` knows `.get_secret_value()` exists.
    assert settings.google_api_key is not None
    assert "super-secret-key" not in str(settings.google_api_key)
    assert "super-secret-key" not in repr(settings.google_api_key)
    assert "super-secret-key" not in str(settings.model_dump())
    # Explicit unwrap is the only place the raw secret should ever be read.
    assert settings.google_api_key.get_secret_value() == "super-secret-key"

    # Verify the second fallback alias (`SENTINELOPS_GOOGLE_API_KEY`) works too.
    monkeypatch.delenv("GOOGLE_API_KEY")
    monkeypatch.setenv("SENTINELOPS_GOOGLE_API_KEY", "prefixed-secret")
    fallback_settings = Settings(_env_file=None)
    assert fallback_settings.google_api_key is not None
    assert fallback_settings.google_api_key.get_secret_value() == "prefixed-secret"


# Table-driven tests (like Go's `[]struct{...}` subtests): each `pytest.param` runs
# as its own named test case, so one failure never hides the rest.
@pytest.mark.parametrize(
    ("invalid_kwargs", "expected_field"),
    [
        pytest.param({"window_seconds": 0}, "window_seconds", id="window-zero"),
        pytest.param({"window_seconds": -5}, "window_seconds", id="window-negative"),
        pytest.param({"env": "staging"}, "env", id="unknown-env"),
        pytest.param({"log_level": "TRACE"}, "log_level", id="unknown-log-level"),
        pytest.param({"app_name": ""}, "app_name", id="empty-app-name"),
        pytest.param({"gemini_model": ""}, "gemini_model", id="empty-gemini-model"),
    ],
)
def test_settings_rejects_invalid_values(
    invalid_kwargs: dict[str, Any],
    expected_field: str,
) -> None:
    """Verify invalid field values fail fast with a `ValidationError` on that field.

    Uses:
    - `@pytest.mark.parametrize` (runs 6 independent named sub-cases).
    - No `conftest.py` fixtures or `monkeypatch` (passes invalid kwargs directly).

    Exercises:
    - `sentinelops.config.Settings` validation (`gt=0`, `min_length=1`, `Environment`,
      and `LogLevel` literal constraints).
    """
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, **invalid_kwargs)

    # Assert *which* field failed, not just that some exception was raised.
    error_fields = {err["loc"] for err in exc_info.value.errors()}
    assert (expected_field,) in error_fields


def test_settings_is_immutable() -> None:
    """Verify mutating an attribute on a frozen `Settings` instance raises `ValidationError`.

    Uses:
    - No fixtures (creates a fresh `Settings(_env_file=None)` instance inline).

    Exercises:
    - `sentinelops.config.Settings` `model_config["frozen"] = True` runtime guard.
    """
    settings = Settings(_env_file=None)

    # `setattr` tests Pydantic's runtime `frozen=True` guard without tripping `ty`
    # on a direct attribute assignment to a frozen model field.
    with pytest.raises(ValidationError, match="frozen"):
        setattr(settings, "app_name", "other")  # noqa: B010


def test_load_settings_caches_singleton(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify `@lru_cache(maxsize=1)` returns the same `Settings` instance across calls.

    Uses:
    - Built-in pytest `monkeypatch` fixture.
    - Local helper `_clear_settings_env`.
    - Bypasses `conftest.py::test_settings` to test the cached default factory itself.

    Exercises:
    - `sentinelops.config.load_settings` (`@lru_cache(maxsize=1)` object identity).
    """
    _clear_settings_env(monkeypatch)
    load_settings.cache_clear()
    try:
        first = load_settings()
        second = load_settings()
        # `is` checks object identity (exact same cached instance), not just equality.
        assert first is second
    finally:
        # Always clear module-level caches in `finally:` so later tests start clean.
        load_settings.cache_clear()
