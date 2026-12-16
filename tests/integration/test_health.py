"""ASGI integration tests for `GET /healthz` and `app_lifespan` (Phase 1.2)."""


async def test_healthz_returns_ok_payload() -> None:
    """Verify `GET /healthz` returns HTTP 200 and expected `HealthResponse` JSON fields."""
    raise NotImplementedError


async def test_app_lifespan_toggles_ready_state() -> None:
    """Verify `app.state.ready` is `True` inside `AsyncTestClient` and `False` after exit."""
    raise NotImplementedError


async def test_openapi_schema_registers_healthz() -> None:
    """Verify `GET /schema/openapi.json` returns HTTP 200 and includes `/healthz`."""
    raise NotImplementedError
