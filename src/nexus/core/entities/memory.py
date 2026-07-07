from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID


class MemoryType(StrEnum):
    """The four memory kinds Nexus reasons about.

    WORKING memory never becomes a `MemoryRecord` — it's transient,
    per-session scratch space held directly in a `WorkingMemoryStore` and
    is never embedded or written to the vector store. It's still part of
    this enum so code that talks about memory kinds has one vocabulary.
    """

    WORKING = "working"
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"


@dataclass
class MemoryRecord:
    """A single long-term memory (episodic, semantic, or procedural).

    This is the domain shape; how it's embedded/stored is entirely behind
    `core.ports.vector_store.VectorStore` and `core.ports.embedding_provider`.
    """

    id: UUID
    memory_type: MemoryType
    content: str
    source: str
    created_at: datetime
    importance_score: float = 0.5
    embedding_model: str = ""
    tags: list[str] = field(default_factory=list)
    conversation_id: UUID | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    """Generic, opt-in bag for provenance a specific source wants to carry
    (e.g. document ingestion's page/section/chunk_index — see
    `core/entities/document.ChunkMetadata`). Deliberately untyped and
    unrestricted: this file doesn't know or care what any caller puts here,
    which is what keeps the memory subsystem from depending on document
    loaders (or any other future memory source)."""
