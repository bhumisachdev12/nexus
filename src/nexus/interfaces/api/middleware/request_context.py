import json
import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from nexus.config.container import get_container
from nexus.shared.request_context import set_request_id

logger = logging.getLogger("nexus.request")

REQUEST_ID_HEADER = "X-Request-ID"
CONVERSATION_ID_HEADER = "X-Conversation-Id"


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Assigns a request id and logs one structured summary line per request.

    Combined into a single middleware, rather than two separate ones, so
    the request id is guaranteed to be set before anything downstream runs
    and the timing wraps exactly the request/response pair being logged —
    no dependence on Starlette's middleware-ordering semantics.
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())
        set_request_id(request_id)
        request.state.request_id = request_id

        start = time.monotonic()
        response = await call_next(request)
        latency_ms = round((time.monotonic() - start) * 1000, 2)

        response.headers[REQUEST_ID_HEADER] = request_id

        logger.info(
            json.dumps(
                {
                    "request_id": request_id,
                    "endpoint": request.url.path,
                    "method": request.method,
                    "status_code": response.status_code,
                    "success": response.status_code < 400,
                    "latency_ms": latency_ms,
                    "conversation_id": response.headers.get(CONVERSATION_ID_HEADER),
                    "provider": get_container().settings.llm_provider,
                }
            )
        )

        return response
