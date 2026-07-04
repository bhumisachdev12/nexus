from fastapi import FastAPI

from nexus.config.container import get_container
from nexus.interfaces.api.middleware.request_context import RequestContextMiddleware
from nexus.interfaces.api.v1.routers import chat, health
from nexus.shared.errors import register_exception_handlers
from nexus.shared.logging import configure_logging


def create_app() -> FastAPI:
    container = get_container()
    configure_logging(container.settings.log_level)

    app = FastAPI(
        title=container.settings.app_name,
        debug=container.settings.debug,
    )

    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)

    app.include_router(health.router, prefix="/api/v1")
    app.include_router(chat.router, prefix="/api/v1")

    return app


app = create_app()
