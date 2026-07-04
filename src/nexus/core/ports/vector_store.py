from dataclasses import dataclass
from typing import Any, Protocol


@dataclass
class VectorMatch:
    id: str
    document: str
    metadata: dict[str, Any]
    distance: float | None = None
    """None for filter-only reads (`get_all`) where no similarity was computed."""


@dataclass
class VectorStoreFilter:
    """Vendor-neutral metadata filter for `query`/`get_all`/general use.

    `equals` and `any_of` are ANDed together across fields. Deliberately
    minimal (no nested boolean trees) so every backend can translate it
    into its own native query DSL (Chroma's `$and`/`$in`, Qdrant's
    `Filter`, a SQL `WHERE` clause for pgvector, ...) entirely inside the
    adapter — `application/` never needs to know which backend is active.
    """

    equals: dict[str, str] | None = None
    any_of: dict[str, list[str]] | None = None


class VectorStore(Protocol):
    """A generic vector index: embeddings in, similarity matches out.

    Deliberately knows nothing about `MemoryRecord` — it stores whatever
    `document` string and flat `metadata` dict it's given. Translating
    between `MemoryRecord` and this shape is `application/memory`'s job,
    so swapping Chroma for Qdrant/pgvector later means writing one new
    adapter, not touching the memory subsystem's application logic.
    """

    async def upsert(
        self, id: str, embedding: list[float], document: str, metadata: dict[str, Any]
    ) -> None: ...

    async def query(
        self, embedding: list[float], top_k: int, filter: VectorStoreFilter | None = None
    ) -> list[VectorMatch]:
        """Return the `top_k` nearest matches, most similar first."""
        ...

    async def get_all(
        self, filter: VectorStoreFilter | None = None, limit: int | None = None
    ) -> list[VectorMatch]:
        """Fetch by metadata filter only, with no similarity ranking involved."""
        ...

    async def delete(self, id: str) -> None: ...
