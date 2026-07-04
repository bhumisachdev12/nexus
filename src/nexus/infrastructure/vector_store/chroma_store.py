import asyncio
from typing import Any

import chromadb

from nexus.core.ports.vector_store import VectorMatch, VectorStoreFilter


class ChromaVectorStore:
    """VectorStore implementation backed by an embedded ChromaDB collection.

    Implements `core.ports.vector_store.VectorStore` structurally. Chroma's
    client is synchronous, so every call is offloaded via
    `asyncio.to_thread` to avoid blocking the event loop; Chroma's own
    `$and`/`$eq`/`$in` filter syntax is translated from the vendor-neutral
    `VectorStoreFilter` entirely inside this module.
    """

    def __init__(self, persist_directory: str, collection_name: str) -> None:
        self._client = chromadb.PersistentClient(path=persist_directory)
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    async def upsert(
        self, id: str, embedding: list[float], document: str, metadata: dict[str, Any]
    ) -> None:
        await asyncio.to_thread(
            self._collection.upsert,
            ids=[id],
            embeddings=[embedding],
            documents=[document],
            metadatas=[metadata],
        )

    async def query(
        self, embedding: list[float], top_k: int, filter: VectorStoreFilter | None = None
    ) -> list[VectorMatch]:
        result = await asyncio.to_thread(
            self._collection.query,
            query_embeddings=[embedding],
            n_results=top_k,
            where=_to_chroma_where(filter),
        )
        ids = result["ids"][0]
        documents = result["documents"][0]
        metadatas = result["metadatas"][0]
        distances = result["distances"][0]
        return [
            VectorMatch(
                id=ids[i], document=documents[i], metadata=metadatas[i], distance=distances[i]
            )
            for i in range(len(ids))
        ]

    async def get_all(
        self, filter: VectorStoreFilter | None = None, limit: int | None = None
    ) -> list[VectorMatch]:
        result = await asyncio.to_thread(
            self._collection.get, where=_to_chroma_where(filter), limit=limit
        )
        ids = result["ids"]
        documents = result["documents"]
        metadatas = result["metadatas"]
        return [
            VectorMatch(id=ids[i], document=documents[i], metadata=metadatas[i], distance=None)
            for i in range(len(ids))
        ]

    async def delete(self, id: str) -> None:
        await asyncio.to_thread(self._collection.delete, ids=[id])


def _to_chroma_where(filter: VectorStoreFilter | None) -> dict[str, Any] | None:
    if filter is None:
        return None

    clauses: list[dict[str, Any]] = []
    for field, value in (filter.equals or {}).items():
        clauses.append({field: {"$eq": value}})
    for field, values in (filter.any_of or {}).items():
        clauses.append({field: {"$in": values}})

    if not clauses:
        return None
    return clauses[0] if len(clauses) == 1 else {"$and": clauses}
