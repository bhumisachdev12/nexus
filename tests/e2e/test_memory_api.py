import pytest
from httpx import ASGITransport, AsyncClient

from nexus.application.memory.memory_manager import MemoryManager
from nexus.core.entities.memory import MemoryType
from nexus.interfaces.api.v1 import deps
from nexus.main import app
from tests.fakes.embedding_provider import FakeEmbeddingProvider
from tests.fakes.vector_store import FakeVectorStore
from tests.fakes.working_memory_store import FakeWorkingMemoryStore


@pytest.fixture
def memory_manager():
    manager = MemoryManager(FakeVectorStore(), FakeEmbeddingProvider(), FakeWorkingMemoryStore())
    app.dependency_overrides[deps.get_memory_manager] = lambda: manager
    yield manager
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_browse_memory_returns_stored_records(memory_manager) -> None:
    await memory_manager.store("remember this", MemoryType.SEMANTIC, source="chat")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/memory")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["content"] == "remember this"
    assert body[0]["memory_type"] == "semantic"


@pytest.mark.asyncio
async def test_search_memory_with_query_param(memory_manager) -> None:
    await memory_manager.store("apples and oranges", MemoryType.SEMANTIC, source="chat")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/memory", params={"query": "fruit"})

    assert response.status_code == 200
    assert len(response.json()) == 1


@pytest.mark.asyncio
async def test_delete_memory_removes_it_from_subsequent_browse(memory_manager) -> None:
    record = await memory_manager.store("delete me", MemoryType.SEMANTIC, source="chat")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        delete_response = await client.delete(f"/api/v1/memory/{record.id}")
        list_response = await client.get("/api/v1/memory")

    assert delete_response.status_code == 204
    assert list_response.json() == []


@pytest.mark.asyncio
async def test_browse_memory_filters_by_memory_type(memory_manager) -> None:
    await memory_manager.store("episodic one", MemoryType.EPISODIC, source="chat")
    await memory_manager.store("semantic one", MemoryType.SEMANTIC, source="chat")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/memory", params={"memory_type": "episodic"})

    body = response.json()
    assert len(body) == 1
    assert body[0]["content"] == "episodic one"
