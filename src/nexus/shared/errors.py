from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from nexus.core.exceptions import (
    ConversationNotFoundError,
    EmbeddingProviderError,
    LLMProviderError,
    ProviderNotFoundError,
)
from nexus.infrastructure.mcp.models import MCPError, MCPServerNotFoundError
from nexus.shared.request_context import get_request_id


def register_exception_handlers(app: FastAPI) -> None:
    """Map domain exceptions to HTTP responses.

    Keeps `core`/`application` free of any knowledge of HTTP status codes —
    they raise plain Python exceptions, and only this module (part of the
    interfaces layer) translates them.
    """

    @app.exception_handler(ConversationNotFoundError)
    async def handle_conversation_not_found(
        _request: Request, exc: ConversationNotFoundError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404, content={"detail": str(exc), "request_id": get_request_id()}
        )

    @app.exception_handler(LLMProviderError)
    async def handle_llm_provider_error(
        _request: Request, exc: LLMProviderError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=503, content={"detail": str(exc), "request_id": get_request_id()}
        )

    @app.exception_handler(EmbeddingProviderError)
    async def handle_embedding_provider_error(
        _request: Request, exc: EmbeddingProviderError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=503, content={"detail": str(exc), "request_id": get_request_id()}
        )

    @app.exception_handler(ProviderNotFoundError)
    async def handle_provider_not_found(
        _request: Request, exc: ProviderNotFoundError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404, content={"detail": str(exc), "request_id": get_request_id()}
        )

    @app.exception_handler(MCPServerNotFoundError)
    async def handle_mcp_server_not_found(
        _request: Request, exc: MCPServerNotFoundError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404, content={"detail": str(exc), "request_id": get_request_id()}
        )

    @app.exception_handler(MCPError)
    async def handle_mcp_error(_request: Request, exc: MCPError) -> JSONResponse:
        return JSONResponse(
            status_code=502, content={"detail": str(exc), "request_id": get_request_id()}
        )
