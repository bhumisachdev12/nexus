import json
from uuid import uuid4

import pytest

from nexus.application.memory.consolidation import MemoryConsolidationService
from nexus.application.memory.memory_manager import MemoryManager
from nexus.core.entities.memory import MemoryType
from tests.fakes.embedding_provider import FakeEmbeddingProvider
from tests.fakes.vector_store import FakeVectorStore
from tests.fakes.working_memory_store import FakeWorkingMemoryStore


def _make_services() -> tuple[MemoryManager, MemoryConsolidationService, FakeVectorStore]:
    vector_store = FakeVectorStore()
    embeddings = FakeEmbeddingProvider()
    manager = MemoryManager(vector_store, embeddings, FakeWorkingMemoryStore())
    consolidation = MemoryConsolidationService(vector_store, embeddings)
    return manager, consolidation, vector_store


@pytest.mark.asyncio
async def test_merges_exact_duplicate_content_keeping_higher_importance() -> None:
    manager, consolidation, vector_store = _make_services()
    await manager.store(
        "the user likes tea",
        MemoryType.SEMANTIC,
        source="chat",
        importance_score=0.3,
        tags=["drink"],
    )
    await manager.store(
        "the user likes tea",
        MemoryType.SEMANTIC,
        source="chat",
        importance_score=0.9,
        tags=["preference"],
    )

    removed = await consolidation.deduplicate_exact_content(MemoryType.SEMANTIC)

    assert removed == 1
    remaining = list(vector_store._items.values())
    assert len(remaining) == 1
    survivor_metadata = remaining[0]["metadata"]
    assert survivor_metadata["importance_score"] == 0.9
    assert set(json.loads(survivor_metadata["tags_json"])) == {"drink", "preference"}


@pytest.mark.asyncio
async def test_does_not_merge_distinct_content() -> None:
    manager, consolidation, vector_store = _make_services()
    await manager.store("fact one", MemoryType.SEMANTIC, source="chat")
    await manager.store("fact two", MemoryType.SEMANTIC, source="chat")

    removed = await consolidation.deduplicate_exact_content(MemoryType.SEMANTIC)

    assert removed == 0
    assert len(vector_store._items) == 2


@pytest.mark.asyncio
async def test_scopes_deduplication_to_memory_type() -> None:
    manager, consolidation, vector_store = _make_services()
    await manager.store("same text", MemoryType.SEMANTIC, source="chat")
    await manager.store("same text", MemoryType.EPISODIC, source="chat")

    removed = await consolidation.deduplicate_exact_content(MemoryType.SEMANTIC)

    assert removed == 0
    assert len(vector_store._items) == 2


@pytest.mark.asyncio
async def test_scopes_deduplication_to_conversation_id() -> None:
    manager, consolidation, vector_store = _make_services()
    conversation_id = uuid4()
    await manager.store(
        "same text", MemoryType.EPISODIC, source="chat", conversation_id=conversation_id
    )
    await manager.store("same text", MemoryType.EPISODIC, source="chat")

    removed = await consolidation.deduplicate_exact_content(
        MemoryType.EPISODIC, conversation_id=conversation_id
    )

    assert removed == 0
    assert len(vector_store._items) == 2
