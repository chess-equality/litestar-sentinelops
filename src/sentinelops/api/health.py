"""Liveness and readiness health endpoint for SentinelOps (Phase 1.2)."""

from typing import Literal

import msgspec
from litestar import get
from litestar.datastructures import State

from sentinelops.config import Environment, Settings


class HealthResponse(msgspec.Struct, frozen=True, kw_only=True):
    """Immutable wire response returned by `GET /healthz`."""

    status: Literal["ok"]
    app_name: str
    environment: Environment
    ready: bool


@get("/healthz", sync_to_thread=False)
def get_health(app_settings: Settings, state: State) -> HealthResponse:
    """Return current application health and ASGI lifespan readiness state."""
    return HealthResponse(
        status="ok",
        app_name=app_settings.app_name,
        environment=app_settings.env,
        # Guard against calls before `app_lifespan` sets `ready` (e.g., direct unit tests
        # passing an empty `State()`).
        ready=bool(getattr(state, "ready", False)),
    )
