from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nexus.application.documents.chunking import ChunkingStrategy, chunk_blocks
from nexus.application.documents.cleaner import clean_text
from nexus.application.documents.dto import DocumentSummary, IngestionResult
from nexus.application.documents.metadata import compute_chunk_hash, compute_file_hash
from nexus.application.memory.memory_manager import MemoryManager
from nexus.application.memory.memory_mappers import metadata_to_memory_record
from nexus.core.entities.document import ChunkMetadata, LoadedDocument, TextBlock
from nexus.core.entities.memory import MemoryType
from nexus.core.ports.document_loader import DocumentLoader
from nexus.core.ports.vector_store import VectorStore, VectorStoreFilter

DOCUMENT_MEMORY_SOURCE = "document"


@dataclass
class _ExistingChunk:
    memory_id: str
    file_hash: str
    chunk_hash: str


class DocumentIngestionService:
    """Load -> clean -> chunk -> extract metadata -> store (which embeds), via `MemoryManager`.

    Deliberately doesn't add a new retrieval path: document chunks are
    stored as ordinary `MemoryType.SEMANTIC` memories with
    `source="document"`, which is exactly what makes them show up
    automatically in `MemoryManager.retrieve()` alongside chat/agent
    memories (requirement 7 — "no special APIs"). Dedup/incremental-reuse
    bookkeeping is this service's own concern: it queries the same
    `VectorStore` `MemoryManager` uses, rather than adding new surface to
    `MemoryManager` itself (its only change this phase is the generic,
    opt-in `metadata` field/param — see core/entities/memory.py).
    """

    def __init__(
        self,
        loaders: dict[str, DocumentLoader],
        chunking_strategy: ChunkingStrategy,
        memory_manager: MemoryManager,
        vector_store: VectorStore,
    ) -> None:
        self._loaders = loaders
        self._chunking_strategy = chunking_strategy
        self._memory_manager = memory_manager
        self._vector_store = vector_store

    async def ingest(
        self, path: Path, *, tags: list[str] | None = None, force: bool = False
    ) -> IngestionResult:
        """`force=True` (the API's "reindex" action) bypasses the file-hash
        dedup short-circuit below but still reuses/replaces chunks the same
        way a normal re-ingest of a changed file would — it does not
        duplicate storage, it just doesn't trust the hash match.
        """
        source = str(path)
        file_hash = compute_file_hash(path.read_bytes())

        existing = await self._existing_chunks(source)
        if (
            not force
            and existing
            and all(chunk.file_hash == file_hash for chunk in existing.values())
        ):
            return IngestionResult(
                source=source,
                is_duplicate=True,
                total_chunks=len(existing),
                chunks_stored=0,
                chunks_reused=len(existing),
                chunks_removed=0,
            )

        document = await self._load(path)
        chunks = self._chunk_document(document, source, file_hash)

        stored = 0
        reused = 0
        for chunk_metadata, chunk_text in chunks:
            prior = existing.get(chunk_metadata.chunk_index)
            if prior is not None and prior.chunk_hash == chunk_metadata.chunk_hash:
                reused += 1
                continue

            if prior is not None:
                # this index existed before but its content changed — drop the
                # stale memory first so a changed chunk doesn't leave an orphan.
                await self._vector_store.delete(prior.memory_id)

            await self._memory_manager.store(
                chunk_text,
                MemoryType.SEMANTIC,
                source=DOCUMENT_MEMORY_SOURCE,
                tags=list(tags or []),
                metadata=_metadata_to_dict(chunk_metadata),
            )
            stored += 1

        removed = 0
        for index, prior in existing.items():
            if index >= len(chunks):
                await self._vector_store.delete(prior.memory_id)
                removed += 1

        return IngestionResult(
            source=source,
            is_duplicate=False,
            total_chunks=len(chunks),
            chunks_stored=stored,
            chunks_reused=reused,
            chunks_removed=removed,
        )

    def _chunk_document(
        self, document: LoadedDocument, source: str, file_hash: str
    ) -> list[tuple[ChunkMetadata, str]]:
        raw_pieces: list[tuple[str, str | None, int | None]] = []
        for page_number, page_blocks in enumerate(document.pages, start=1):
            cleaned = [
                TextBlock(text=clean_text(block.text), section=block.section)
                for block in page_blocks
                if block.text.strip()
            ]
            page_value = page_number if document.has_pagination else None
            for chunk_text, section in chunk_blocks(cleaned, self._chunking_strategy):
                raw_pieces.append((chunk_text, section, page_value))

        total = len(raw_pieces)
        results = []
        for index, (chunk_text, section, page_value) in enumerate(raw_pieces):
            metadata = ChunkMetadata(
                source=source,
                title=document.title,
                page=page_value,
                section=section,
                chunk_index=index,
                total_chunks=total,
                file_hash=file_hash,
                chunk_hash=compute_chunk_hash(chunk_text),
            )
            results.append((metadata, chunk_text))
        return results

    async def list_documents(self) -> list[DocumentSummary]:
        """Group stored chunks by `source` — there's no separate documents
        table, so this is the read side of the same storage `ingest()`
        writes to and `_existing_chunks()` already queries.
        """
        matches = await self._vector_store.get_all(
            filter=VectorStoreFilter(equals={"source": DOCUMENT_MEMORY_SOURCE})
        )
        by_source: dict[str, list[dict]] = {}
        for match in matches:
            record = metadata_to_memory_record(match.id, match.document, match.metadata)
            source = record.metadata.get("source")
            if source is None:
                continue
            by_source.setdefault(source, []).append(record.metadata)

        summaries = []
        for source, chunk_metadatas in by_source.items():
            first = chunk_metadatas[0]
            summaries.append(
                DocumentSummary(
                    source=source,
                    title=first.get("title"),
                    indexed_chunks=len(chunk_metadatas),
                    file_hash=first.get("file_hash", ""),
                )
            )
        return sorted(summaries, key=lambda s: s.source)

    async def delete_document(self, source: str) -> int:
        """Delete every chunk belonging to `source`; returns how many were removed."""
        existing = await self._existing_chunks(source)
        for chunk in existing.values():
            await self._vector_store.delete(chunk.memory_id)
        return len(existing)

    async def _load(self, path: Path) -> LoadedDocument:
        loader = self._loaders.get(path.suffix.lower())
        if loader is None:
            raise ValueError(f"No loader registered for file extension: {path.suffix!r}")
        return await loader.load(path)

    async def _existing_chunks(self, source: str) -> dict[int, _ExistingChunk]:
        matches = await self._vector_store.get_all(
            filter=VectorStoreFilter(equals={"source": DOCUMENT_MEMORY_SOURCE})
        )
        result: dict[int, _ExistingChunk] = {}
        for match in matches:
            record = metadata_to_memory_record(match.id, match.document, match.metadata)
            if record.metadata.get("source") != source:
                continue
            index = record.metadata.get("chunk_index")
            if index is None:
                continue
            result[index] = _ExistingChunk(
                memory_id=match.id,
                file_hash=record.metadata.get("file_hash", ""),
                chunk_hash=record.metadata.get("chunk_hash", ""),
            )
        return result


def _metadata_to_dict(metadata: ChunkMetadata) -> dict[str, Any]:
    return {
        "source": metadata.source,
        "title": metadata.title,
        "page": metadata.page,
        "section": metadata.section,
        "chunk_index": metadata.chunk_index,
        "total_chunks": metadata.total_chunks,
        "file_hash": metadata.file_hash,
        "chunk_hash": metadata.chunk_hash,
    }
