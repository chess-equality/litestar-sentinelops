"""Litestar application factory and ASGI lifespan management (Phase 1.2)."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from litestar import Litestar

from litestar_sentinelops.config import Settings


@asynccontextmanager
async def app_lifespan(app: Litestar) -> AsyncGenerator[None]:
    """Manage ASGI startup and shutdown state transitions on `app.state`.

    TODO (Phase 1.2): Mark `app.state.ready = True` on startup and ensure
    `app.state.ready = False` in a `finally:` block on shutdown.
    """
    raise NotImplementedError
    yield


def create_app(settings: Settings | None = None) -> Litestar:
    """Construct and configure a `Litestar` ASGI application instance.

    TODO (Phase 1.2): Resolve `settings` (or `load_settings()`), wire `get_health`,
    `app_lifespan`, and app-cached `Provide` dependency for `app_settings`.
    """
    raise NotImplementedError
