import json
from datetime import UTC, datetime
from uuid import uuid4

import httpx
import pytest

from nexus.core.entities.conversation import Message, Role
from nexus.core.exceptions import LLMProviderError, ProviderAuthenticationError
from nexus.infrastructure.llm.openai_provider import OpenAIProvider


def _message(content: str) -> Message:
    return Message(
        id=uuid4(),
        conversation_id=uuid4(),
        role=Role.USER,
        content=content,
        created_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_chat_returns_full_reply_content() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer sk-test"
        body = json.loads(request.content)
        assert body["model"] == "gpt-4o-mini"
        assert body["stream"] is False
        assert body["messages"] == [{"role": "user", "content": "hi"}]
        return httpx.Response(
            200, json={"choices": [{"message": {"role": "assistant", "content": "hello!"}}]}
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAIProvider(api_key="sk-test", model="gpt-4o-mini", client=client)

    reply = await provider.chat([_message("hi")])

    assert reply == "hello!"


@pytest.mark.asyncio
async def test_stream_chat_yields_content_deltas_until_done() -> None:
    lines = [
        "data: " + json.dumps({"choices": [{"delta": {"content": "hel"}}]}),
        "data: " + json.dumps({"choices": [{"delta": {"content": "lo"}}]}),
        "data: [DONE]",
    ]
    body = "\n".join(lines).encode()

    def handler(request: httpx.Request) -> httpx.Response:
        body_json = json.loads(request.content)
        assert body_json["stream"] is True
        return httpx.Response(200, content=body)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAIProvider(api_key="sk-test", model="gpt-4o-mini", client=client)

    deltas = [chunk async for chunk in provider.stream_chat([_message("hi")])]

    assert deltas == ["hel", "lo"]


@pytest.mark.asyncio
async def test_chat_raises_authentication_error_on_401() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "invalid api key"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAIProvider(api_key="bad-key", model="gpt-4o-mini", client=client)

    with pytest.raises(ProviderAuthenticationError):
        await provider.chat([_message("hi")])


@pytest.mark.asyncio
async def test_chat_raises_llm_provider_error_when_unreachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAIProvider(api_key="sk-test", model="gpt-4o-mini", client=client)

    with pytest.raises(LLMProviderError):
        await provider.chat([_message("hi")])


def test_exposes_configured_model_name() -> None:
    provider = OpenAIProvider(api_key="sk-test", model="gpt-4o-mini")

    assert provider.model_name == "gpt-4o-mini"


@pytest.mark.asyncio
async def test_health_reports_available_when_reachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/models"
        return httpx.Response(200, json={"data": []})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAIProvider(api_key="sk-test", model="gpt-4o-mini", client=client)

    health = await provider.health()

    assert health.available is True


@pytest.mark.asyncio
async def test_health_reports_unavailable_when_unreachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OpenAIProvider(api_key="sk-test", model="gpt-4o-mini", client=client)

    health = await provider.health()

    assert health.available is False
