"""Unit tests for `Settings` validation, aliases, masking, and immutability (Phase 1.2)."""

import pytest


def test_settings_defaults_when_env_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify default field values when `SENTINELOPS_*` and `GOOGLE_API_KEY` are unset."""
    raise NotImplementedError


def test_settings_env_overrides_and_secret_masking(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify env overrides parse cleanly and `SecretStr` masks `GOOGLE_API_KEY` output."""
    raise NotImplementedError


def test_settings_rejects_invalid_values() -> None:
    """Verify invalid `window_seconds`, `env`, `log_level`, or empty strings fail validation.

    Tip: Decorate with `@pytest.mark.parametrize` to test multiple invalid payloads cleanly.
    """
    raise NotImplementedError


def test_settings_is_immutable() -> None:
    """Verify mutating an attribute on a frozen `Settings` instance raises `ValidationError`."""
    raise NotImplementedError
