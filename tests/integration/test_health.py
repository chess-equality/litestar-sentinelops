"""ASGI integration tests for `GET /healthz`, lifespan, and OpenAPI (Phase 1.2).

How these tests tap into `tests/conftest.py`:
- Request-level tests inject `test_client` (which pulls in `test_app` and
  `test_settings` automatically) to exercise the *entire* in-memory ASGI stack:
  lifespan hooks, `Provide` / `NamedDependency`, routing, `msgspec`, and OpenAPI.
- Tests that must inspect state *before/after* lifespan or skip ASGI altogether
  inject `test_settings` directly and bypass `test_app` / `test_client`.
- Because `pyproject.toml` sets `asyncio_mode = "auto"`, `async def test_*`
  functions run automatically on an isolated per-test `asyncio` event loop.
"""

from litestar import Litestar
from litestar.datastructures import State
from litestar.status_codes import HTTP_200_OK
from litestar.testing import AsyncTestClient

from sentinelops.api.health import HealthResponse, get_health
from sentinelops.app import create_app
from sentinelops.config import Environment, Settings


async def test_healthz_returns_ok_payload(test_client: AsyncTestClient[Litestar]) -> None:
    """Verify `GET /healthz` returns HTTP 200 and expected `HealthResponse` JSON fields.

    Uses:
    - `tests/conftest.py::test_client` (which chains `test_app` <- `test_settings`).

    Exercises:
    - `sentinelops.app.app_lifespan` (sets `app.state.ready = True` on startup).
    - `sentinelops.app.provide_settings` (cached `NamedDependency[Settings]` DI).
    - `sentinelops.api.health.get_health` and `HealthResponse` JSON encoding.
    """
    # Request flow inside `test_client.get("/healthz")`:
    #   1. `app_lifespan` already ran on fixture entry (`app.state.ready = True`).
    #   2. `Provide(provide_settings, use_cache=True)` resolves `app_settings`.
    #   3. Litestar's built-in `state` extractor injects `app.state`.
    #   4. `get_health` returns a frozen `HealthResponse` (`msgspec.Struct`).
    #   5. Litestar serializes the struct to JSON in C (`StrEnum` -> `"testing"`).
    response = await test_client.get("/healthz")

    assert response.status_code == HTTP_200_OK
    assert response.headers["content-type"].startswith("application/json")
    assert response.json() == {
        "status": "ok",
        "app_name": "sentinelops",
        "environment": "testing",
        "ready": True,
    }


async def test_app_lifespan_toggles_ready_state(test_settings: Settings) -> None:
    """Verify `app.state.ready` is `True` inside `AsyncTestClient` and `False` after exit.

    Uses:
    - `tests/conftest.py::test_settings`.
    - Bypasses `test_app` and `test_client` so this test can assert on `app.state`
      *before* entering and *after* exiting `async with AsyncTestClient(app=app)`.

    Exercises:
    - `sentinelops.app.create_app` (no startup side effects before lifespan runs).
    - `sentinelops.app.app_lifespan` (startup sets `True`; `finally:` sets `False`).
    - `sentinelops.api.health.get_health` (reflects `ready: True` mid-lifespan).
    """
    # Constructing the app via `create_app()` must NOT trigger startup side effects.
    app = create_app(settings=test_settings)
    assert "ready" not in app.state

    # Entering `async with` dispatches ASGI `lifespan.startup`.
    async with AsyncTestClient(app=app) as client:
        assert app.state.ready is True
        response = await client.get("/healthz")
        assert response.status_code == HTTP_200_OK
        assert response.json()["ready"] is True

    # Exiting `async with` dispatches ASGI `lifespan.shutdown`, running `finally:`.
    assert app.state.ready is False


async def test_openapi_schema_registers_healthz(test_client: AsyncTestClient[Litestar]) -> None:
    """Verify `GET /schema/openapi.json` returns HTTP 200 and includes `/healthz`.

    Uses:
    - `tests/conftest.py::test_client` (which chains `test_app` <- `test_settings`).

    Exercises:
    - `OpenAPIConfig` title derivation in `sentinelops.app.create_app`.
    - Route & schema registration of `sentinelops.api.health.get_health` (`/healthz`).
    """
    response = await test_client.get("/schema/openapi.json")

    assert response.status_code == HTTP_200_OK
    schema = response.json()
    assert schema["info"]["title"] == "sentinelops API"
    assert "/healthz" in schema["paths"]
    assert "get" in schema["paths"]["/healthz"]


def test_get_health_direct_unit_call_without_asgi(test_settings: Settings) -> None:
    """Demonstrate calling a Litestar handler's underlying `.fn` with zero ASGI stack.

    Uses:
    - `tests/conftest.py::test_settings`.
    - Bypasses `test_app` and `test_client` entirely to test the handler directly
      as a plain synchronous Python function with an empty `State()`.

    Exercises:
    - `sentinelops.api.health.get_health` (via `.fn`) defensive
      `getattr(state, "ready", False)` fallback when lifespan has not run.
    - `sentinelops.api.health.HealthResponse` struct equality.

    Why this works:
    - `@get(...)` wraps your function in a Litestar `HTTPRouteHandler` whose
      original callable lives at `.fn`.
    - Because Litestar uses `NamedDependency[T]` in the type annotation instead of
      FastAPI `Depends(...)` default objects, you can call `get_health.fn(...)`
      directly with plain values.
    """
    result = get_health.fn(app_settings=test_settings, state=State())

    assert result == HealthResponse(
        status="ok",
        app_name="sentinelops",
        environment=Environment.TESTING,
        ready=False,
    )
