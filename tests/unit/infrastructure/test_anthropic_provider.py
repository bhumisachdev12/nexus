import json
from datetime import UTC, datetime
from uuid import uuid4

import httpx
import pytest

from nexus.core.entities.conversation import Message, Role
from nexus.core.exceptions import LLMProviderError, ProviderAuthenticationError
from nexus.infrastructure.llm.anthropic_provider import AnthropicProvider


def _message(role: Role, content: str) -> Message:
    return Message(
        id=uuid4(),
        conversation_id=uuid4(),
        role=role,
        content=content,
        created_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_chat_returns_full_reply_content() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/messages"
        assert request.headers["x-api-key"] == "sk-ant-test"
        assert request.headers["anthropic-version"] == "2023-06-01"
        body = json.loads(request.content)
        assert body["max_tokens"] > 0
        assert body["messages"] == [{"role": "user", "content": "hi"}]
        return httpx.Response(
            200, json={"content": [{"type": "text", "text": "hello!"}]}
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = AnthropicProvider(
        api_key="sk-ant-test", model="claude-3-5-sonnet-20241022", client=client
    )

    reply = await provider.chat([_message(Role.USER, "hi")])

    assert reply == "hello!"


@pytest.mark.asyncio
async def test_system_messages_are_pulled_into_the_system_field() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["system"] == "be concise"
        assert body["messages"] == [{"role": "user", "content": "hi"}]
        return httpx.Response(200, json={"content": [{"type": "text", "text": "ok"}]})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = AnthropicProvider(
        api_key="sk-ant-test", model="claude-3-5-sonnet-20241022", client=client
    )

    await provider.chat([_message(Role.SYSTEM, "be concise"), _message(Role.USER, "hi")])


@pytest.mark.asyncio
async def test_stream_chat_yields_text_deltas() -> None:
    lines = [
        "data: "
        + json.dumps({"type": "content_block_delta", "delta": {"text": "hel"}}),
        "data: "
        + json.dumps({"type": "content_block_delta", "delta": {"text": "lo"}}),
        "data: " + json.dumps({"type": "message_stop"}),
    ]
    body = "\n".join(lines).encode()

    def handler(request: httpx.Request) -> httpx.Response:
        body_json = json.loads(request.content)
        assert body_json["stream"] is True
        return httpx.Response(200, content=body)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = AnthropicProvider(
        api_key="sk-ant-test", model="claude-3-5-sonnet-20241022", client=client
    )

    deltas = [chunk async for chunk in provider.stream_chat([_message(Role.USER, "hi")])]

    assert deltas == ["hel", "lo"]


@pytest.mark.asyncio
async def test_chat_raises_authentication_error_on_401() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "invalid api key"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = AnthropicProvider(
        api_key="bad-key", model="claude-3-5-sonnet-20241022", client=client
    )

    with pytest.raises(ProviderAuthenticationError):
        await provider.chat([_message(Role.USER, "hi")])


@pytest.mark.asyncio
async def test_chat_raises_llm_provider_error_when_unreachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = AnthropicProvider(
        api_key="sk-ant-test", model="claude-3-5-sonnet-20241022", client=client
    )

    with pytest.raises(LLMProviderError):
        await provider.chat([_message(Role.USER, "hi")])


def test_exposes_configured_model_name() -> None:
    provider = AnthropicProvider(api_key="sk-ant-test", model="claude-3-5-sonnet-20241022")

    assert provider.model_name == "claude-3-5-sonnet-20241022"


@pytest.mark.asyncio
async def test_health_reports_available_when_reachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/messages"
        return httpx.Response(200, json={"content": [{"type": "text", "text": "pong"}]})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = AnthropicProvider(
        api_key="sk-ant-test", model="claude-3-5-sonnet-20241022", client=client
    )

    health = await provider.health()

    assert health.available is True


@pytest.mark.asyncio
async def test_health_reports_unavailable_when_unreachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = AnthropicProvider(
        api_key="sk-ant-test", model="claude-3-5-sonnet-20241022", client=client
    )

    health = await provider.health()

    assert health.available is False
