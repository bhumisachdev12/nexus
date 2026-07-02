from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest

from nexus.core.entities.conversation import Conversation, Message, Role
from nexus.infrastructure.persistence.models import Base
from nexus.infrastructure.persistence.repositories.conversation_repository import (
    SQLAlchemyConversationRepository,
)
from nexus.infrastructure.persistence.session import create_engine, create_session_factory


@pytest.fixture
async def repo(tmp_path: Path) -> SQLAlchemyConversationRepository:
    engine = create_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = create_session_factory(engine)
    async with session_factory() as session:
        yield SQLAlchemyConversationRepository(session)

    await engine.dispose()


def _conversation() -> Conversation:
    now = datetime.now(UTC)
    return Conversation(id=uuid4(), title=None, created_at=now, updated_at=now)


def _message(conversation_id, role: Role, content: str) -> Message:
    return Message(
        id=uuid4(),
        conversation_id=conversation_id,
        role=role,
        content=content,
        created_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_create_and_get_conversation_round_trips(repo) -> None:
    conversation = _conversation()

    await repo.create_conversation(conversation)
    fetched = await repo.get_conversation(conversation.id)

    assert fetched is not None
    assert fetched.id == conversation.id


@pytest.mark.asyncio
async def test_get_conversation_returns_none_when_missing(repo) -> None:
    assert await repo.get_conversation(uuid4()) is None


@pytest.mark.asyncio
async def test_messages_persist_in_chronological_order(repo) -> None:
    conversation = _conversation()
    await repo.create_conversation(conversation)

    await repo.add_message(_message(conversation.id, Role.USER, "first"))
    await repo.add_message(_message(conversation.id, Role.ASSISTANT, "second"))

    messages = await repo.get_messages(conversation.id)

    assert [m.content for m in messages] == ["first", "second"]


@pytest.mark.asyncio
async def test_add_message_bumps_conversation_updated_at(repo) -> None:
    conversation = _conversation()
    await repo.create_conversation(conversation)

    await repo.add_message(_message(conversation.id, Role.USER, "hi"))
    fetched = await repo.get_conversation(conversation.id)

    assert fetched.updated_at >= conversation.updated_at
