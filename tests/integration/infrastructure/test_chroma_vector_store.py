from pathlib import Path

import pytest

from nexus.core.ports.vector_store import VectorStoreFilter
from nexus.infrastructure.vector_store.chroma_store import ChromaVectorStore


@pytest.fixture
def store(tmp_path: Path) -> ChromaVectorStore:
    return ChromaVectorStore(persist_directory=str(tmp_path / "chroma"), collection_name="test")


@pytest.mark.asyncio
async def test_upsert_and_query_round_trips(store: ChromaVectorStore) -> None:
    await store.upsert("a", [1.0, 0.0, 0.0], "document a", {"memory_type": "episodic"})
    await store.upsert("b", [0.0, 1.0, 0.0], "document b", {"memory_type": "semantic"})

    matches = await store.query([1.0, 0.0, 0.0], top_k=2)

    assert matches[0].id == "a"
    assert matches[0].document == "document a"
    assert matches[0].distance is not None
    assert matches[0].distance < matches[1].distance


@pytest.mark.asyncio
async def test_query_respects_equals_filter(store: ChromaVectorStore) -> None:
    await store.upsert("a", [1.0, 0.0], "doc a", {"memory_type": "episodic"})
    await store.upsert("b", [1.0, 0.0], "doc b", {"memory_type": "semantic"})

    matches = await store.query(
        [1.0, 0.0], top_k=5, filter=VectorStoreFilter(equals={"memory_type": "semantic"})
    )

    assert [m.id for m in matches] == ["b"]


@pytest.mark.asyncio
async def test_query_respects_any_of_filter(store: ChromaVectorStore) -> None:
    await store.upsert("a", [1.0, 0.0], "doc a", {"memory_type": "episodic"})
    await store.upsert("b", [1.0, 0.0], "doc b", {"memory_type": "semantic"})
    await store.upsert("c", [1.0, 0.0], "doc c", {"memory_type": "procedural"})

    matches = await store.query(
        [1.0, 0.0],
        top_k=5,
        filter=VectorStoreFilter(any_of={"memory_type": ["episodic", "procedural"]}),
    )

    assert {m.id for m in matches} == {"a", "c"}


@pytest.mark.asyncio
async def test_get_all_returns_matches_without_similarity_search(store: ChromaVectorStore) -> None:
    await store.upsert("a", [1.0, 0.0], "doc a", {"memory_type": "episodic"})
    await store.upsert("b", [9.0, 9.0], "doc b", {"memory_type": "episodic"})

    matches = await store.get_all(filter=VectorStoreFilter(equals={"memory_type": "episodic"}))

    assert {m.id for m in matches} == {"a", "b"}
    assert all(m.distance is None for m in matches)


@pytest.mark.asyncio
async def test_get_all_respects_limit(store: ChromaVectorStore) -> None:
    for i in range(5):
        await store.upsert(f"id-{i}", [float(i), 0.0], f"doc {i}", {"memory_type": "episodic"})

    matches = await store.get_all(limit=2)

    assert len(matches) == 2


@pytest.mark.asyncio
async def test_delete_removes_the_record(store: ChromaVectorStore) -> None:
    await store.upsert("a", [1.0, 0.0], "doc a", {"memory_type": "episodic"})

    await store.delete("a")
    matches = await store.get_all()

    assert matches == []


@pytest.mark.asyncio
async def test_upsert_overwrites_existing_id(store: ChromaVectorStore) -> None:
    await store.upsert("a", [1.0, 0.0], "original", {"memory_type": "episodic"})
    await store.upsert("a", [1.0, 0.0], "updated", {"memory_type": "episodic"})

    matches = await store.get_all()

    assert len(matches) == 1
    assert matches[0].document == "updated"
