import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Response
from fastapi.responses import StreamingResponse

from nexus.application.chat.dto import SendMessageInput
from nexus.application.chat.stream_message import PreparedStream, StreamMessageUseCase
from nexus.core.exceptions import LLMProviderError
from nexus.interfaces.api.middleware.request_context import CONVERSATION_ID_HEADER
from nexus.interfaces.api.v1.deps import SendMessageUseCaseDep, StreamMessageUseCaseDep
from nexus.interfaces.api.v1.schemas.chat import ChatRequest, ChatResponse, MessageResponse

router = APIRouter(tags=["chat"])


@router.post("/chat")
async def post_chat(
    request: ChatRequest,
    response: Response,
    send_message_use_case: SendMessageUseCaseDep,
    stream_message_use_case: StreamMessageUseCaseDep,
):
    input_data = SendMessageInput(
        content=request.message, conversation_id=request.conversation_id
    )

    if request.stream:
        # Everything that can fail with a clean HTTP status (e.g. an unknown
        # conversation_id -> 404) happens here, before the stream opens.
        prepared = await stream_message_use_case.prepare(input_data)
        return StreamingResponse(
            _stream_as_sse(stream_message_use_case, prepared),
            media_type="text/event-stream",
            headers={CONVERSATION_ID_HEADER: str(prepared.conversation_id)},
        )

    result = await send_message_use_case.execute(input_data)
    response.headers[CONVERSATION_ID_HEADER] = str(result.conversation_id)
    return ChatResponse(
        conversation_id=result.conversation_id,
        message=MessageResponse(
            role=result.message.role.value, content=result.message.content
        ),
    )


async def _stream_as_sse(
    use_case: StreamMessageUseCase, prepared: PreparedStream
) -> AsyncIterator[str]:
    try:
        async for chunk in use_case.execute(prepared):
            payload = {
                "conversation_id": str(chunk.conversation_id),
                "delta": chunk.delta,
                "done": chunk.done,
            }
            yield f"data: {json.dumps(payload)}\n\n"
    except LLMProviderError as exc:
        # The response is already committed to a 200 by this point, so a
        # failure can only be surfaced as an in-band SSE error event.
        yield f"event: error\ndata: {json.dumps({'detail': str(exc)})}\n\n"
