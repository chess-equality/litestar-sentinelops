"""Litestar application factory and ASGI lifespan management (Phase 1.2).

Default main app entry point.

To run:
`litestar run --reload`

See `LITESTAR_APP` environment variable.
"""
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from litestar import Litestar, get
from litestar.datastructures import State
from litestar.logging import LoggingConfig
from litestar.openapi import OpenAPIConfig
from litestar.openapi.plugins import RedocRenderPlugin, SwaggerRenderPlugin, ScalarRenderPlugin

from sentinelops.config import Settings, load_settings

logger = logging.getLogger(__name__)  # resolves to "sentinelops.app"


@asynccontextmanager
async def app_lifespan(app: Litestar) -> AsyncGenerator[None]:
    """Manage ASGI startup and shutdown state transitions on `app.state`.

    (Phase 1.2): Mark `app.state.ready = True` on startup and ensure
    `app.state.ready = False` in a `finally:` block on shutdown.
    """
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
    """Construct and configure a `Litestar` ASGI application instance.

    (Phase 1.2): Resolve `settings` (or `load_settings()`), wire `get_health`,
    `app_lifespan`, and app-cached `Provide` dependency for `app_settings`.
    """
    active_settings = settings if settings is not None else load_settings()

    logging_config = LoggingConfig(
        root={"level": active_settings.log_level, "handlers": ["queue_listener"]},
    )

    return Litestar(
        openapi_config=OpenAPIConfig(
            title="Sentinel Ops API",
            version="1.0.0",
            render_plugins=[
                RedocRenderPlugin(version="v2.5.4"),  # Pin to v2.x instead of "latest"
                SwaggerRenderPlugin(),
                ScalarRenderPlugin(),
            ],
        ),
        route_handlers=[index, get_book],
        lifespan=[app_lifespan],
        state=State({"settings": active_settings}),
        logging_config=logging_config,
    )


@get("/")
async def index() -> str:
    return "Hello from Litestar Framework!"


@get("/books/{book_id:int}")
async def get_book(book_id: int) -> dict[str, int]:
    return {"book_id": book_id}
