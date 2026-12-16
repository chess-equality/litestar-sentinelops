"""Liveness and readiness health endpoint for SentinelOps (Phase 1.2)."""

import msgspec
from litestar import get
from litestar.datastructures import State

from litestar_sentinelops.config import Settings


class HealthResponse(msgspec.Struct, frozen=True, kw_only=True):
    """Immutable wire response returned by `GET /healthz`.

    TODO (Phase 1.2): Declare fields `status`, `app_name`, `environment`, and `ready`.
    """


@get("/healthz", sync_to_thread=False)
def get_health(app_settings: Settings, state: State) -> HealthResponse:
    """Return current application health and ASGI lifespan readiness state."""
    raise NotImplementedError
