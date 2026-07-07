from uuid import uuid4

import pytest

from nexus.application.memory.memory_manager import MemoryManager
from nexus.core.entities.memory import MemoryType
from tests.fakes.embedding_provider import FakeEmbeddingProvider
from tests.fakes.vector_store import FakeVectorStore
from tests.fakes.working_memory_store import FakeWorkingMemoryStore


def _make_manager(
    vectors: dict[str, list[float]] | None = None,
) -> tuple[MemoryManager, FakeVectorStore]:
    vector_store = FakeVectorStore()
    embeddings = FakeEmbeddingProvider(vectors=vectors)
    manager = MemoryManager(vector_store, embeddings, FakeWorkingMemoryStore())
    return manager, vector_store


@pytest.mark.asyncio
async def test_store_persists_record_with_full_metadata() -> None:
    manager, vector_store = _make_manager()

    record = await manager.store(
        "the user prefers dark mode",
        MemoryType.PROCEDURAL,
        source="chat",
        importance_score=0.8,
        tags=["preference"],
    )

    stored = vector_store._items[str(record.id)]
    assert stored["document"] == "the user prefers dark mode"
    assert stored["metadata"]["memory_type"] == "procedural"
    assert stored["metadata"]["source"] == "chat"
    assert stored["metadata"]["importance_score"] == 0.8
    assert stored["metadata"]["embedding_model"] == "fake-embedding-model"


@pytest.mark.asyncio
async def test_store_accepts_and_round_trips_generic_metadata() -> None:
    manager, _vector_store = _make_manager()

    record = await manager.store(
        "chunk text",
        MemoryType.SEMANTIC,
        source="document",
        metadata={"page": 2, "chunk_index": 0},
    )

    assert record.metadata == {"page": 2, "chunk_index": 0}


@pytest.mark.asyncio
async def test_retrieve_ranks_closer_embedding_first() -> None:
    manager, _vector_store = _make_manager(
        vectors={
            "query": [0.0, 0.0],
            "close memory": [0.1, 0.0],
            "far memory": [5.0, 5.0],
        }
    )
    await manager.store("close memory", MemoryType.EPISODIC, source="chat")
    await manager.store("far memory", MemoryType.EPISODIC, source="chat")

    results = await manager.retrieve("query", top_k=2)

    assert [r.record.content for r in results] == ["close memory", "far memory"]


@pytest.mark.asyncio
async def test_retrieve_filters_by_memory_type() -> None:
    manager, _vector_store = _make_manager()
    await manager.store("a fact", MemoryType.SEMANTIC, source="chat")
    await manager.store("an event", MemoryType.EPISODIC, source="chat")

    results = await manager.retrieve("query", memory_types=[MemoryType.SEMANTIC], top_k=5)

    assert [r.record.content for r in results] == ["a fact"]


@pytest.mark.asyncio
async def test_retrieve_filters_by_conversation_id() -> None:
    manager, _vector_store = _make_manager()
    conversation_id = uuid4()
    await manager.store(
        "in this conversation", MemoryType.EPISODIC, source="chat", conversation_id=conversation_id
    )
    await manager.store("in another conversation", MemoryType.EPISODIC, source="chat")

    results = await manager.retrieve("query", conversation_id=conversation_id, top_k=5)

    assert [r.record.content for r in results] == ["in this conversation"]


@pytest.mark.asyncio
async def test_working_memory_remember_recall_clear() -> None:
    manager, _vector_store = _make_manager()
    session_id = "session-1"

    await manager.remember_working(session_id, "step 1 done")
    await manager.remember_working(session_id, "step 2 done")
    recalled = await manager.recall_working(session_id)
    assert recalled == ["step 1 done", "step 2 done"]

    await manager.clear_working(session_id)
    assert await manager.recall_working(session_id) == []


@pytest.mark.asyncio
async def test_working_memory_never_touches_vector_store() -> None:
    manager, vector_store = _make_manager()

    await manager.remember_working("session-1", "ephemeral note")

    assert vector_store._items == {}


@pytest.mark.asyncio
async def test_list_all_returns_every_stored_record_most_recent_first() -> None:
    manager, _vector_store = _make_manager()

    first = await manager.store("first memory", MemoryType.SEMANTIC, source="chat")
    second = await manager.store("second memory", MemoryType.SEMANTIC, source="chat")

    records = await manager.list_all()

    assert [r.id for r in records] == [second.id, first.id]


@pytest.mark.asyncio
async def test_list_all_filters_by_memory_type() -> None:
    manager, _vector_store = _make_manager()

    await manager.store("episodic", MemoryType.EPISODIC, source="chat")
    semantic = await manager.store("semantic", MemoryType.SEMANTIC, source="chat")

    records = await manager.list_all(memory_types=[MemoryType.SEMANTIC])

    assert [r.id for r in records] == [semantic.id]


@pytest.mark.asyncio
async def test_list_all_respects_limit() -> None:
    manager, _vector_store = _make_manager()
    for i in range(3):
        await manager.store(f"memory {i}", MemoryType.SEMANTIC, source="chat")

    records = await manager.list_all(limit=2)

    assert len(records) == 2


@pytest.mark.asyncio
async def test_delete_removes_the_record_from_the_vector_store() -> None:
    manager, vector_store = _make_manager()
    record = await manager.store("delete me", MemoryType.SEMANTIC, source="chat")

    await manager.delete(str(record.id))

    assert str(record.id) not in vector_store._items
    assert await manager.list_all() == []
