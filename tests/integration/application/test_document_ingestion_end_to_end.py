from pathlib import Path

import pytest

from nexus.application.documents.chunking import build_chunking_strategy
from nexus.application.documents.ingestion_service import DocumentIngestionService
from nexus.application.memory.memory_manager import MemoryManager
from nexus.core.entities.memory import MemoryType
from nexus.infrastructure.document_loaders.factory import build_document_loaders
from tests.fakes.embedding_provider import FakeEmbeddingProvider
from tests.fakes.vector_store import FakeVectorStore
from tests.fakes.working_memory_store import FakeWorkingMemoryStore


@pytest.mark.asyncio
async def test_ingested_markdown_document_is_retrievable_with_no_special_api(
    tmp_path: Path,
) -> None:
    """Proves requirement 7: MemoryManager.retrieve() surfaces document
    chunks automatically, through the exact same call a chat/agent memory
    would use — no document-specific retrieval method exists or is needed.
    """
    path = tmp_path / "handbook.md"
    path.write_text(
        "# Employee Handbook\n\n"
        "All employees get unlimited paid time off.\n\n"
        "## Expenses\n\n"
        "Submit expense reports within thirty days of purchase.\n"
    )

    vector_store = FakeVectorStore()
    embeddings = FakeEmbeddingProvider(
        vectors={
            "All employees get unlimited paid time off.": [1.0, 0.0],
            "how much vacation do employees get": [1.0, 0.0],
        }
    )
    memory_manager = MemoryManager(vector_store, embeddings, FakeWorkingMemoryStore())

    service = DocumentIngestionService(
        loaders=build_document_loaders(),
        chunking_strategy=build_chunking_strategy("paragraph", chunk_size=200),
        memory_manager=memory_manager,
        vector_store=vector_store,
    )

    result = await service.ingest(path)
    assert result.is_duplicate is False
    assert result.chunks_stored > 0

    # No document-specific retrieval call — this is the same MemoryManager.retrieve()
    # a chat use case or an agent would call for any other kind of memory.
    ranked = await memory_manager.retrieve("how much vacation do employees get", top_k=3)

    assert any("paid time off" in r.record.content for r in ranked)
    top_match = ranked[0]
    assert top_match.record.source == "document"
    assert top_match.record.metadata["title"] == "Employee Handbook"
    assert top_match.record.metadata["section"] == "Employee Handbook"


@pytest.mark.asyncio
async def test_document_memories_are_retrieved_alongside_other_memory_types(
    tmp_path: Path,
) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("The quarterly report is due on Friday.")

    vector_store = FakeVectorStore()
    embeddings = FakeEmbeddingProvider(
        vectors={
            "The quarterly report is due on Friday.": [1.0, 0.0],
            "the user prefers dark mode": [5.0, 5.0],
            "when is the quarterly report due": [1.0, 0.0],
        }
    )
    memory_manager = MemoryManager(vector_store, embeddings, FakeWorkingMemoryStore())
    service = DocumentIngestionService(
        loaders=build_document_loaders(),
        chunking_strategy=build_chunking_strategy("paragraph", chunk_size=200),
        memory_manager=memory_manager,
        vector_store=vector_store,
    )
    await service.ingest(path)
    await memory_manager.store(
        "the user prefers dark mode", MemoryType.PROCEDURAL, source="chat"
    )

    ranked = await memory_manager.retrieve("when is the quarterly report due", top_k=5)

    sources = {r.record.source for r in ranked}
    assert "document" in sources
    assert "chat" in sources
