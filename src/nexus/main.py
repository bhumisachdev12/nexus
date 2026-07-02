from fastapi import FastAPI

from nexus.config.container import get_container
from nexus.interfaces.api.v1.routers import health
from nexus.shared.logging import configure_logging


def create_app() -> FastAPI:
    container = get_container()
    configure_logging(container.settings.log_level)

    app = FastAPI(
        title=container.settings.app_name,
        debug=container.settings.debug,
    )

    app.include_router(health.router, prefix="/api/v1")

    return app


app = create_app()
