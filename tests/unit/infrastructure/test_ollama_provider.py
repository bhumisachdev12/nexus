import json
from datetime import UTC, datetime
from uuid import uuid4

import httpx
import pytest

from nexus.core.entities.conversation import Message, Role
from nexus.core.exceptions import LLMProviderError, ProviderModelNotFoundError
from nexus.infrastructure.llm.ollama_provider import OllamaProvider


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
        assert request.url.path == "/api/chat"
        body = json.loads(request.content)
        assert body["stream"] is False
        assert body["messages"] == [{"role": "user", "content": "hi"}]
        return httpx.Response(200, json={"message": {"role": "assistant", "content": "hello!"}})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OllamaProvider(base_url="http://localhost:11434", model="llama3.2", client=client)

    reply = await provider.chat([_message("hi")])

    assert reply == "hello!"


@pytest.mark.asyncio
async def test_stream_chat_yields_content_deltas_until_done() -> None:
    lines = [
        {"message": {"role": "assistant", "content": "hel"}, "done": False},
        {"message": {"role": "assistant", "content": "lo"}, "done": False},
        {"message": {"role": "assistant", "content": ""}, "done": True},
    ]
    body = "\n".join(json.dumps(line) for line in lines).encode()

    def handler(request: httpx.Request) -> httpx.Response:
        body_json = json.loads(request.content)
        assert body_json["stream"] is True
        return httpx.Response(200, content=body)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OllamaProvider(base_url="http://localhost:11434", model="llama3.2", client=client)

    deltas = [chunk async for chunk in provider.stream_chat([_message("hi")])]

    assert deltas == ["hel", "lo"]


@pytest.mark.asyncio
async def test_chat_raises_llm_provider_error_when_unreachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OllamaProvider(base_url="http://localhost:11434", model="llama3.2", client=client)

    with pytest.raises(LLMProviderError):
        await provider.chat([_message("hi")])


def test_exposes_configured_model_name() -> None:
    provider = OllamaProvider(base_url="http://localhost:11434", model="llama3.2")

    assert provider.model_name == "llama3.2"


@pytest.mark.asyncio
async def test_chat_raises_model_not_found_error_on_404() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": "model 'llama3.2' not found"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OllamaProvider(base_url="http://localhost:11434", model="llama3.2", client=client)

    with pytest.raises(ProviderModelNotFoundError):
        await provider.chat([_message("hi")])


@pytest.mark.asyncio
async def test_health_reports_available_when_reachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/tags"
        return httpx.Response(200, json={"models": []})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OllamaProvider(base_url="http://localhost:11434", model="llama3.2", client=client)

    health = await provider.health()

    assert health.available is True


@pytest.mark.asyncio
async def test_health_reports_unavailable_when_unreachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    provider = OllamaProvider(base_url="http://localhost:11434", model="llama3.2", client=client)

    health = await provider.health()

    assert health.available is False
    assert health.detail is not None
