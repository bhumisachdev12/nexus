from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from nexus.config.container import get_container
from nexus.interfaces.api.middleware.request_context import RequestContextMiddleware
from nexus.interfaces.api.v1.routers import (
    agents,
    chat,
    conversations,
    documents,
    health,
    jobs,
    mcp,
    memory,
    providers,
    settings,
)
from nexus.shared.errors import register_exception_handlers
from nexus.shared.logging import configure_logging


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Starts the background job worker pool (Phase 8 built it, deliberately
    not auto-started, deferring exactly this hook) so jobs enqueued through
    the API (document ingestion, agent runs — Phase 10) actually execute
    instead of sitting PENDING forever.
    """
    container = get_container()
    await container.job_worker_pool.start()
    yield
    await container.job_worker_pool.shutdown()


def create_app() -> FastAPI:
    container = get_container()
    configure_logging(container.settings.log_level)

    app = FastAPI(
        title=container.settings.app_name,
        debug=container.settings.debug,
        lifespan=lifespan,
    )

    # Single-user, local-first (see project architecture notes) — the
    # frontend (Phase 10) runs on a separate dev-server origin, so CORS is
    # opened for local development rather than gated behind auth that
    # doesn't exist anywhere else in this codebase.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Conversation-Id"],
    )
    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)

    app.include_router(health.router, prefix="/api/v1")
    app.include_router(chat.router, prefix="/api/v1")
    app.include_router(conversations.router, prefix="/api/v1")
    app.include_router(memory.router, prefix="/api/v1")
    app.include_router(documents.router, prefix="/api/v1")
    app.include_router(jobs.router, prefix="/api/v1")
    app.include_router(providers.router, prefix="/api/v1")
    app.include_router(mcp.router, prefix="/api/v1")
    app.include_router(agents.router, prefix="/api/v1")
    app.include_router(settings.router, prefix="/api/v1")

    return app


app = create_app()
