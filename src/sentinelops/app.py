"""Litestar application factory and ASGI lifespan management (Phase 1.2).

Default main app entry point.

To run:
`litestar run --reload`

See `LITESTAR_APP` environment variable.
"""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from litestar import Litestar
from litestar.datastructures import State
from litestar.di import Provide
from litestar.logging import LoggingConfig
from litestar.openapi import OpenAPIConfig
from litestar.openapi.plugins import RedocRenderPlugin, ScalarRenderPlugin, SwaggerRenderPlugin

from sentinelops.api.health import get_health
from sentinelops.config import Settings, load_settings

logger = logging.getLogger(__name__)  # resolves to "sentinelops.app"


def provide_settings(state: State) -> Settings:
    """Extract the app-scoped `Settings` instance from ASGI state.

    Because `State({"settings": active_settings})` is stored on the app and
    Litestar injects `state: State` into `Provide(...)` callables just like
    route handlers, this stays a clean, directly testable top-level function:
    - Avoids nested closures inside `create_app()`.
    - Shares one per-app source of truth with `app_lifespan`, while each
      `create_app(...)` call still gets its own cached `Provide` instance.
    """
    settings: Settings = state.settings
    return settings


@asynccontextmanager
async def app_lifespan(app: Litestar) -> AsyncGenerator[None]:
    """Manage ASGI startup and shutdown readiness transitions on `app.state`."""
    settings: Settings = app.state.settings
    logger.info(
        "Starting %s (env=%s, gemini_model=%s, api_key_configured=%s, window_seconds=%d)",
        settings.app_name,
        settings.env,
        settings.gemini_model,
        settings.google_api_key is not None,
        settings.window_seconds,
    )
    app.state.ready = True
    try:
        yield
    finally:
        app.state.ready = False
        logger.info("Shutting down %s", settings.app_name)


def create_app(settings: Settings | None = None) -> Litestar:
    """Construct and configure a `Litestar` ASGI application instance."""
    active_settings = settings if settings is not None else load_settings()

    logging_config = LoggingConfig(
        root={"level": active_settings.log_level, "handlers": ["queue_listener"]},
    )

    return Litestar(
        openapi_config=OpenAPIConfig(
            title=f"{active_settings.app_name} API",
            version="1.0.0",
            render_plugins=[
                RedocRenderPlugin(version="v2.5.4"),  # Pin to v2.x instead of "latest"
                SwaggerRenderPlugin(),
                ScalarRenderPlugin(),
            ],
        ),
        route_handlers=[get_health],
        lifespan=[app_lifespan],
        dependencies={
            "app_settings": Provide(provide_settings, use_cache=True, sync_to_thread=False),
            # Reading `state.settings` is pure in-memory access with no blocking I/O;
            # `sync_to_thread=False` avoids unnecessary worker-thread dispatch.
        },
        state=State({"settings": active_settings}),
        # Litestar always attaches a `State` container in `__init__`; passing one
        # here pre-seeds `app.state` immediately.
        logging_config=logging_config,
    )
