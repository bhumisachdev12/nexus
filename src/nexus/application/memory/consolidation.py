from collections import defaultdict
from uuid import UUID

from nexus.application.memory.memory_mappers import (
    memory_record_to_metadata,
    metadata_to_memory_record,
)
from nexus.core.entities.memory import MemoryRecord, MemoryType
from nexus.core.ports.embedding_provider import EmbeddingProvider
from nexus.core.ports.vector_store import VectorStore, VectorStoreFilter


class MemoryConsolidationService:
    """Post-processes stored memories — deduplication today, summarization/merging later.

    Kept separate from `MemoryManager` on purpose: consolidation is
    maintenance (can run periodically or offline), not something every
    store/retrieve call needs. It depends on the same ports MemoryManager
    does rather than on MemoryManager itself, so adding a future
    LLM-based `summarize()` never touches the retrieval API.
    """

    def __init__(self, vector_store: VectorStore, embedding_provider: EmbeddingProvider) -> None:
        self._vector_store = vector_store
        self._embeddings = embedding_provider

    async def deduplicate_exact_content(
        self, memory_type: MemoryType, *, conversation_id: UUID | None = None
    ) -> int:
        """Merge memories with byte-identical content within scope.

        The survivor keeps the higher importance score and the union of
        both memories' tags; the rest are deleted. Returns how many
        records were removed.
        """
        equals: dict[str, str] = {"memory_type": memory_type.value}
        if conversation_id is not None:
            equals["conversation_id"] = str(conversation_id)

        matches = await self._vector_store.get_all(filter=VectorStoreFilter(equals=equals))
        records = [metadata_to_memory_record(m.id, m.document, m.metadata) for m in matches]

        groups: dict[str, list[MemoryRecord]] = defaultdict(list)
        for record in records:
            groups[record.content].append(record)

        removed = 0
        for group in groups.values():
            if len(group) <= 1:
                continue
            removed += await self._merge_group(group)

        return removed

    async def _merge_group(self, group: list[MemoryRecord]) -> int:
        survivor = max(group, key=lambda r: r.importance_score)
        survivor.tags = sorted({tag for record in group for tag in record.tags})

        for record in group:
            if record.id != survivor.id:
                await self._vector_store.delete(str(record.id))

        embedding = await self._embeddings.embed(survivor.content)
        await self._vector_store.upsert(
            str(survivor.id), embedding, survivor.content, memory_record_to_metadata(survivor)
        )
        return len(group) - 1
