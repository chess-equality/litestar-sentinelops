"""Shared pytest fixtures for SentinelOps unit and integration tests.

How pytest discovers and wires this file:
- Any `conftest.py` is loaded automatically by pytest (no imports needed).
- Test functions request fixtures simply by declaring a matching parameter name,
  e.g. `async def test_healthz(test_client: AsyncTestClient[Litestar])`.
- Fixtures compose in a 3-node chain:
      `test_settings` (session) -> `test_app` (function) -> `test_client` (function)
- `tests/integration/test_health.py` taps into `test_client` (full ASGI stack)
  or `test_settings` directly (manual lifespan / pure `.fn` unit call).
- `tests/unit/test_config.py` intentionally uses NONE of these fixtures because
  it tests `Settings(...)` construction and validation from scratch.
"""

from collections.abc import AsyncGenerator

import pytest
from litestar import Litestar
from litestar.testing import AsyncTestClient

from sentinelops.app import create_app
from sentinelops.config import Environment, Settings


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    """Return an immutable `Settings` object shared across the whole test session.

    Uses:
    - None (root fixture node; constructs `Settings` directly).

    Exercises:
    - `sentinelops.config.Settings` (with `_env_file=None` and `Environment.TESTING`).

    Used by:
    - `tests/conftest.py::test_app`
    - `tests/integration/test_health.py::test_app_lifespan_toggles_ready_state`
    - `tests/integration/test_health.py::test_get_health_direct_unit_call_without_asgi`

    Why `scope="session"` is safe here:
    - `Settings` sets `frozen=True`, so no test can mutate it and leak state.
    - Passing `_env_file=None` disables reading any local developer `.env` file on
      disk, keeping test runs 100% deterministic across machines and CI.
    """
    return Settings(
        _env_file=None,
        env=Environment.TESTING,
        app_name="sentinelops",
        google_api_key=None,
    )


@pytest.fixture
def test_app(test_settings: Settings) -> Litestar:
    """Build a fresh Litestar app per test function (default pytest scope).

    Uses:
    - `tests/conftest.py::test_settings` (injected by parameter name).

    Exercises:
    - `sentinelops.app.create_app` (wires routes, `app_lifespan`, DI, and `State`).

    Used by:
    - `tests/conftest.py::test_client`

    Why we omit `scope="function"` and do NOT use `scope="session"` here:
    - Pytest defaults to function scope (Ruff `PT003` flags redundant
      `scope="function"`).
    - Unlike frozen `Settings`, a `Litestar` app holds mutable runtime state
      (`app.state.ready`, future pub/sub channels, DB pools), so every test
      gets an isolated instance with zero cross-test contamination.
    - `app.debug = True` enables richer tracebacks when a request fails in tests.
    """
    app = create_app(settings=test_settings)
    app.debug = True
    return app


@pytest.fixture
async def test_client(test_app: Litestar) -> AsyncGenerator[AsyncTestClient[Litestar]]:
    """Yield an in-memory ASGI client bound to `test_app`'s full lifespan.

    Uses:
    - `tests/conftest.py::test_app` (transitively depends on `test_settings`).

    Exercises:
    - `litestar.testing.AsyncTestClient` lifespan (`__aenter__` / `__aexit__`).
    - `sentinelops.app.app_lifespan` (startup sets `ready = True`; shutdown `False`).

    Used by:
    - `tests/integration/test_health.py::test_healthz_returns_ok_payload`
    - `tests/integration/test_health.py::test_openapi_schema_registers_healthz`

    What `async with AsyncTestClient(app=test_app) as client:` does:
    - Wraps `httpx.AsyncClient` over an in-memory ASGI transport
      (`http://testserver.local`), so requests never open a TCP socket.
    - Entering `async with` (`__aenter__`) sends ASGI `lifespan.startup`, which
      runs `app_lifespan` up to `yield` (setting `app.state.ready = True`).
    - Exiting `async with` (`__aexit__`) sends ASGI `lifespan.shutdown`, which
      runs the `finally:` block in `app_lifespan` (`app.state.ready = False`).

    Typing & async notes:
    - `asyncio_mode = "auto"` in `pyproject.toml` makes async fixtures/tests work
      without repeating `@pytest.mark.asyncio` or `@pytest_asyncio.fixture`.
    - `AsyncGenerator[T]` uses PEP 696's single-parameter form (`SendType`
      defaults to `None` on Python 3.13+), satisfying both `ty` and Ruff `UP043`.
    """
    async with AsyncTestClient(app=test_app) as client:
        yield client
