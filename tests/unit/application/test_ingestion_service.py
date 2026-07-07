from pathlib import Path

import pytest

from nexus.application.documents.chunking import ParagraphChunker
from nexus.application.documents.ingestion_service import DocumentIngestionService
from nexus.application.memory.memory_manager import MemoryManager
from nexus.application.memory.memory_mappers import metadata_to_memory_record
from nexus.core.entities.document import LoadedDocument, TextBlock
from tests.fakes.document_loader import FakeDocumentLoader
from tests.fakes.embedding_provider import FakeEmbeddingProvider
from tests.fakes.vector_store import FakeVectorStore
from tests.fakes.working_memory_store import FakeWorkingMemoryStore


def _service(document: LoadedDocument, vector_store: FakeVectorStore) -> DocumentIngestionService:
    memory_manager = MemoryManager(vector_store, FakeEmbeddingProvider(), FakeWorkingMemoryStore())
    return DocumentIngestionService(
        loaders={".fake": FakeDocumentLoader(document)},
        chunking_strategy=ParagraphChunker(max_chunk_size=30),
        memory_manager=memory_manager,
        vector_store=vector_store,
    )


def _two_paragraph_document(second_text: str = "Paragraph two original.") -> LoadedDocument:
    return LoadedDocument(
        title="Doc",
        pages=[
            [
                TextBlock(text="Paragraph one unchanged."),
                TextBlock(text=second_text),
            ]
        ],
        has_pagination=False,
    )


@pytest.mark.asyncio
async def test_first_ingestion_stores_every_chunk(tmp_path: Path) -> None:
    path = tmp_path / "doc.fake"
    path.write_text("version 1")
    vector_store = FakeVectorStore()

    result = await _service(_two_paragraph_document(), vector_store).ingest(path)

    assert result.is_duplicate is False
    assert result.total_chunks == 2
    assert result.chunks_stored == 2
    assert result.chunks_reused == 0
    assert result.chunks_removed == 0
    assert len(vector_store._items) == 2


@pytest.mark.asyncio
async def test_reingesting_identical_file_is_detected_as_duplicate(tmp_path: Path) -> None:
    path = tmp_path / "doc.fake"
    path.write_text("version 1")
    vector_store = FakeVectorStore()
    service = _service(_two_paragraph_document(), vector_store)
    await service.ingest(path)

    result = await service.ingest(path)

    assert result.is_duplicate is True
    assert result.chunks_stored == 0
    assert result.chunks_reused == 2
    assert len(vector_store._items) == 2


@pytest.mark.asyncio
async def test_incremental_reingestion_reuses_unchanged_chunks(tmp_path: Path) -> None:
    path = tmp_path / "doc.fake"
    path.write_text("version 1")
    vector_store = FakeVectorStore()
    await _service(_two_paragraph_document(), vector_store).ingest(path)

    path.write_text("version 2")  # file bytes changed -> not a duplicate
    result = await _service(
        _two_paragraph_document(second_text="Paragraph two MODIFIED."), vector_store
    ).ingest(path)

    assert result.is_duplicate is False
    assert result.chunks_reused == 1  # "Paragraph one unchanged." is byte-identical
    assert result.chunks_stored == 1  # only the modified paragraph is re-embedded/stored
    assert len(vector_store._items) == 2


@pytest.mark.asyncio
async def test_shrinking_document_removes_stale_trailing_chunks(tmp_path: Path) -> None:
    path = tmp_path / "doc.fake"
    path.write_text("version 1")
    vector_store = FakeVectorStore()
    await _service(_two_paragraph_document(), vector_store).ingest(path)

    path.write_text("version 2")
    one_paragraph_document = LoadedDocument(
        title="Doc",
        pages=[[TextBlock(text="Paragraph one unchanged.")]],
        has_pagination=False,
    )
    result = await _service(one_paragraph_document, vector_store).ingest(path)

    assert result.total_chunks == 1
    assert result.chunks_reused == 1
    assert result.chunks_removed == 1
    assert len(vector_store._items) == 1


@pytest.mark.asyncio
async def test_stored_chunks_carry_required_metadata_fields(tmp_path: Path) -> None:
    path = tmp_path / "doc.fake"
    path.write_text("version 1")
    vector_store = FakeVectorStore()

    await _service(_two_paragraph_document(), vector_store).ingest(path)

    records = [
        metadata_to_memory_record(item_id, item["document"], item["metadata"])
        for item_id, item in vector_store._items.items()
    ]
    first = next(r for r in records if r.metadata["chunk_index"] == 0)
    assert first.metadata["source"] == str(path)
    assert first.metadata["title"] == "Doc"
    assert first.metadata["total_chunks"] == 2
    assert "file_hash" in first.metadata
    assert "chunk_hash" in first.metadata


@pytest.mark.asyncio
async def test_unknown_extension_raises_value_error(tmp_path: Path) -> None:
    path = tmp_path / "doc.unknownext"
    path.write_text("content")
    vector_store = FakeVectorStore()

    with pytest.raises(ValueError, match="No loader registered"):
        await _service(_two_paragraph_document(), vector_store).ingest(path)


@pytest.mark.asyncio
async def test_list_documents_summarizes_by_source(tmp_path: Path) -> None:
    path = tmp_path / "doc.fake"
    path.write_text("version 1")
    vector_store = FakeVectorStore()
    service = _service(_two_paragraph_document(), vector_store)
    await service.ingest(path)

    summaries = await service.list_documents()

    assert len(summaries) == 1
    assert summaries[0].source == str(path)
    assert summaries[0].title == "Doc"
    assert summaries[0].indexed_chunks == 2
    assert summaries[0].file_hash


@pytest.mark.asyncio
async def test_list_documents_is_empty_when_nothing_ingested() -> None:
    vector_store = FakeVectorStore()
    service = _service(_two_paragraph_document(), vector_store)

    assert await service.list_documents() == []


@pytest.mark.asyncio
async def test_delete_document_removes_all_its_chunks(tmp_path: Path) -> None:
    path = tmp_path / "doc.fake"
    path.write_text("version 1")
    vector_store = FakeVectorStore()
    service = _service(_two_paragraph_document(), vector_store)
    await service.ingest(path)

    deleted = await service.delete_document(str(path))

    assert deleted == 2
    assert await service.list_documents() == []


@pytest.mark.asyncio
async def test_delete_document_returns_zero_for_unknown_source() -> None:
    vector_store = FakeVectorStore()
    service = _service(_two_paragraph_document(), vector_store)

    assert await service.delete_document("/never/ingested.txt") == 0


@pytest.mark.asyncio
async def test_force_bypasses_the_duplicate_short_circuit(tmp_path: Path) -> None:
    path = tmp_path / "doc.fake"
    path.write_text("version 1")
    vector_store = FakeVectorStore()
    service = _service(_two_paragraph_document(), vector_store)
    await service.ingest(path)

    result = await service.ingest(path, force=True)

    assert result.is_duplicate is False
    assert result.chunks_reused == 2
