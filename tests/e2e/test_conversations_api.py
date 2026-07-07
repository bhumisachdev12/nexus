from datetime import UTC, datetime
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from nexus.core.entities.conversation import Conversation, Message, Role
from nexus.interfaces.api.v1 import deps
from nexus.main import app
from tests.fakes.conversation_repository import FakeConversationRepository


@pytest.fixture
def repo():
    fake = FakeConversationRepository()
    app.dependency_overrides[deps.get_conversation_repository] = lambda: fake
    yield fake
    app.dependency_overrides.clear()


async def _seed_conversation(repo: FakeConversationRepository) -> Conversation:
    now = datetime.now(UTC)
    conversation = Conversation(
        id=uuid4(), title="Hello there", created_at=now, updated_at=now, model_name="llama3.2"
    )
    await repo.create_conversation(conversation)
    await repo.add_message(
        Message(
            id=uuid4(),
            conversation_id=conversation.id,
            role=Role.USER,
            content="hi",
            created_at=now,
        )
    )
    return conversation


@pytest.mark.asyncio
async def test_list_conversations_returns_seeded_conversation(repo) -> None:
    conversation = await _seed_conversation(repo)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/conversations")

    assert response.status_code == 200
    body = response.json()
    assert body[0]["id"] == str(conversation.id)
    assert body[0]["title"] == "Hello there"


@pytest.mark.asyncio
async def test_get_messages_returns_seeded_history(repo) -> None:
    conversation = await _seed_conversation(repo)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(f"/api/v1/conversations/{conversation.id}/messages")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["content"] == "hi"
    assert body[0]["role"] == "user"


@pytest.mark.asyncio
async def test_get_messages_404_for_unknown_conversation(repo) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(f"/api/v1/conversations/{uuid4()}/messages")

    assert response.status_code == 404
