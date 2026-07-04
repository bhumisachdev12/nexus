import math
from typing import Any

from nexus.core.ports.vector_store import VectorMatch, VectorStoreFilter


class FakeVectorStore:
    """In-memory VectorStore for unit tests — no Chroma involved.

    `query` ranks by real Euclidean distance between the query embedding
    and each stored embedding, so tests can craft embeddings that produce
    a predictable, assertable ordering.
    """

    def __init__(self) -> None:
        self._items: dict[str, dict[str, Any]] = {}

    async def upsert(
        self, id: str, embedding: list[float], document: str, metadata: dict[str, Any]
    ) -> None:
        self._items[id] = {"embedding": embedding, "document": document, "metadata": metadata}

    async def query(
        self, embedding: list[float], top_k: int, filter: VectorStoreFilter | None = None
    ) -> list[VectorMatch]:
        candidates = [
            (item_id, item)
            for item_id, item in self._items.items()
            if _matches(item["metadata"], filter)
        ]
        candidates.sort(key=lambda pair: math.dist(embedding, pair[1]["embedding"]))
        return [
            VectorMatch(
                id=item_id,
                document=item["document"],
                metadata=item["metadata"],
                distance=math.dist(embedding, item["embedding"]),
            )
            for item_id, item in candidates[:top_k]
        ]

    async def get_all(
        self, filter: VectorStoreFilter | None = None, limit: int | None = None
    ) -> list[VectorMatch]:
        matches = [
            VectorMatch(id=item_id, document=item["document"], metadata=item["metadata"])
            for item_id, item in self._items.items()
            if _matches(item["metadata"], filter)
        ]
        return matches[:limit] if limit is not None else matches

    async def delete(self, id: str) -> None:
        self._items.pop(id, None)


def _matches(metadata: dict[str, Any], filter: VectorStoreFilter | None) -> bool:
    if filter is None:
        return True
    for field, value in (filter.equals or {}).items():
        if metadata.get(field) != value:
            return False
    for field, values in (filter.any_of or {}).items():
        if metadata.get(field) not in values:
            return False
    return True
