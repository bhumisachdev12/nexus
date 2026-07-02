from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from nexus.core.exceptions import LLMProviderError
from nexus.interfaces.api.v1 import deps
from nexus.main import app
from tests.fakes.conversation_repository import FakeConversationRepository
from tests.fakes.llm_provider import FakeLLMProvider


@pytest.fixture
def fakes():
    repo = FakeConversationRepository()
    llm = FakeLLMProvider(reply="hello from fake llm")

    app.dependency_overrides[deps.get_conversation_repository] = lambda: repo
    app.dependency_overrides[deps.get_llm_provider] = lambda: llm

    yield repo, llm

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_post_chat_creates_conversation_and_returns_reply(fakes) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/chat", json={"message": "hello"})

    assert response.status_code == 200
    body = response.json()
    assert body["message"] == {"role": "assistant", "content": "hello from fake llm"}
    assert "conversation_id" in body


@pytest.mark.asyncio
async def test_post_chat_reuses_conversation_and_preserves_context(fakes) -> None:
    _repo, llm = fakes
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        first = await client.post("/api/v1/chat", json={"message": "first"})
        conversation_id = first.json()["conversation_id"]

        await client.post(
            "/api/v1/chat",
            json={"message": "second", "conversation_id": conversation_id},
        )

    second_call_contents = [m.content for m in llm.received_messages[1]]
    assert second_call_contents == ["first", "hello from fake llm", "second"]


@pytest.mark.asyncio
async def test_post_chat_streams_sse_chunks(fakes) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        async with client.stream(
            "POST", "/api/v1/chat", json={"message": "hi", "stream": True}
        ) as response:
            assert response.status_code == 200
            lines = [line async for line in response.aiter_lines() if line]

    assert lines[0].startswith("data: ")
    assert '"done": true' in lines[-1]


@pytest.mark.asyncio
async def test_post_chat_returns_404_for_unknown_conversation(fakes) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/chat",
            json={"message": "hi", "conversation_id": str(uuid4())},
        )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_post_chat_stream_returns_404_for_unknown_conversation(fakes) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/chat",
            json={"message": "hi", "conversation_id": str(uuid4()), "stream": True},
        )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_post_chat_stream_surfaces_llm_failure_as_sse_error_event(fakes) -> None:
    app.dependency_overrides[deps.get_llm_provider] = lambda: FakeLLMProvider(
        fail_with=LLMProviderError("provider unreachable")
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        async with client.stream(
            "POST", "/api/v1/chat", json={"message": "hi", "stream": True}
        ) as response:
            assert response.status_code == 200
            body = "".join([chunk async for chunk in response.aiter_text()])

    assert "event: error" in body
    assert "provider unreachable" in body
