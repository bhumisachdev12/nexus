from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from nexus.interfaces.api.middleware.request_context import (
    CONVERSATION_ID_HEADER,
    REQUEST_ID_HEADER,
)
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
async def test_response_includes_generated_request_id() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health")

    assert response.headers.get(REQUEST_ID_HEADER)


@pytest.mark.asyncio
async def test_response_echoes_client_supplied_request_id() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/health", headers={REQUEST_ID_HEADER: "client-supplied-id"}
        )

    assert response.headers[REQUEST_ID_HEADER] == "client-supplied-id"


@pytest.mark.asyncio
async def test_error_response_includes_matching_request_id(fakes) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/chat",
            json={"message": "hi", "conversation_id": str(uuid4())},
            headers={REQUEST_ID_HEADER: "known-request-id"},
        )

    assert response.status_code == 404
    assert response.headers[REQUEST_ID_HEADER] == "known-request-id"
    assert response.json()["request_id"] == "known-request-id"


@pytest.mark.asyncio
async def test_chat_response_includes_conversation_id_header(fakes) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/chat", json={"message": "hi"})

    assert response.headers.get(CONVERSATION_ID_HEADER) == response.json()["conversation_id"]
