from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from nexus.application.memory.memory_mappers import (
    memory_record_to_metadata,
    metadata_to_memory_record,
)
from nexus.application.memory.ranking import RankedMemory, RankingWeights, rank_memories
from nexus.core.entities.memory import MemoryRecord, MemoryType
from nexus.core.ports.embedding_provider import EmbeddingProvider
from nexus.core.ports.vector_store import VectorStore, VectorStoreFilter
from nexus.core.ports.working_memory_store import WorkingMemoryStore

DEFAULT_TOP_K = 5
DEFAULT_OVERSAMPLE_FACTOR = 4


class MemoryManager:
    """Coordinates every memory operation Nexus performs.

    Long-term memory (episodic/semantic/procedural) is embedded and stored
    in a `VectorStore`, then re-ranked on retrieval by combining semantic
    similarity with recency and importance (see `ranking.py`) rather than
    trusting raw vector distance alone. Working memory bypasses embedding
    entirely — it's ephemeral scratch space, not something recalled by
    similarity, so it's delegated straight to a `WorkingMemoryStore`.
    """

    def __init__(
        self,
        vector_store: VectorStore,
        embedding_provider: EmbeddingProvider,
        working_memory_store: WorkingMemoryStore,
        oversample_factor: int = DEFAULT_OVERSAMPLE_FACTOR,
    ) -> None:
        self._vector_store = vector_store
        self._embeddings = embedding_provider
        self._working_memory = working_memory_store
        self._oversample_factor = oversample_factor

    async def store(
        self,
        content: str,
        memory_type: MemoryType,
        source: str,
        *,
        importance_score: float = 0.5,
        tags: list[str] | None = None,
        conversation_id: UUID | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryRecord:
        record = MemoryRecord(
            id=uuid4(),
            memory_type=memory_type,
            content=content,
            source=source,
            created_at=datetime.now(UTC),
            importance_score=importance_score,
            embedding_model=self._embeddings.model_name,
            tags=tags or [],
            conversation_id=conversation_id,
            metadata=metadata or {},
        )
        embedding = await self._embeddings.embed(content)
        await self._vector_store.upsert(
            str(record.id), embedding, content, memory_record_to_metadata(record)
        )
        return record

    async def retrieve(
        self,
        query: str,
        *,
        memory_types: list[MemoryType] | None = None,
        top_k: int = DEFAULT_TOP_K,
        conversation_id: UUID | None = None,
        weights: RankingWeights | None = None,
    ) -> list[RankedMemory]:
        query_embedding = await self._embeddings.embed(query)
        filter_ = self._build_filter(memory_types, conversation_id)

        matches = await self._vector_store.query(
            query_embedding, top_k * self._oversample_factor, filter=filter_
        )
        candidates = [
            (metadata_to_memory_record(m.id, m.document, m.metadata), m.distance or 0.0)
            for m in matches
        ]

        return rank_memories(candidates, now=datetime.now(UTC), top_k=top_k, weights=weights)

    async def remember_working(self, session_id: str, content: str) -> None:
        await self._working_memory.append(session_id, content)

    async def recall_working(self, session_id: str) -> list[str]:
        return await self._working_memory.get(session_id)

    async def clear_working(self, session_id: str) -> None:
        await self._working_memory.clear(session_id)

    async def list_all(
        self, *, memory_types: list[MemoryType] | None = None, limit: int | None = None
    ) -> list[MemoryRecord]:
        """Browse long-term memories directly, with no similarity search involved —
        what a memory-browser UI needs, as distinct from `retrieve()`'s
        query-ranked results. Same `get_all`/mapping pattern `retrieve()`
        already uses, just without an embedding or ranking step.
        """
        filter_ = self._build_filter(memory_types, conversation_id=None)
        matches = await self._vector_store.get_all(filter=filter_, limit=limit)
        records = [
            metadata_to_memory_record(m.id, m.document, m.metadata) for m in matches
        ]
        return sorted(records, key=lambda r: r.created_at, reverse=True)

    async def delete(self, memory_id: str) -> None:
        await self._vector_store.delete(memory_id)

    @staticmethod
    def _build_filter(
        memory_types: list[MemoryType] | None, conversation_id: UUID | None
    ) -> VectorStoreFilter | None:
        if memory_types is None and conversation_id is None:
            return None

        any_of = {"memory_type": [t.value for t in memory_types]} if memory_types else None
        equals = {"conversation_id": str(conversation_id)} if conversation_id else None
        return VectorStoreFilter(equals=equals, any_of=any_of)
