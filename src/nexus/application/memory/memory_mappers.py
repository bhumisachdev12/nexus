import json
from datetime import datetime
from typing import Any
from uuid import UUID

from nexus.core.entities.memory import MemoryRecord, MemoryType

CONVERSATION_ID_KEY = "conversation_id"


def memory_record_to_metadata(record: MemoryRecord) -> dict[str, Any]:
    """Flatten a MemoryRecord into the primitive metadata dict VectorStore expects.

    `tags`/`metadata` are JSON-encoded since vector store metadata values
    must be scalars; `conversation_id` is omitted entirely when absent
    rather than stored as null, since some backends don't accept null
    metadata values.
    """
    metadata: dict[str, Any] = {
        "memory_type": record.memory_type.value,
        "source": record.source,
        "created_at": record.created_at.isoformat(),
        "importance_score": record.importance_score,
        "embedding_model": record.embedding_model,
        "tags_json": json.dumps(record.tags),
        "metadata_json": json.dumps(record.metadata),
    }
    if record.conversation_id is not None:
        metadata[CONVERSATION_ID_KEY] = str(record.conversation_id)
    return metadata


def metadata_to_memory_record(id: str, document: str, metadata: dict[str, Any]) -> MemoryRecord:
    conversation_id = metadata.get(CONVERSATION_ID_KEY)
    return MemoryRecord(
        id=UUID(id),
        memory_type=MemoryType(metadata["memory_type"]),
        content=document,
        source=metadata["source"],
        created_at=datetime.fromisoformat(metadata["created_at"]),
        importance_score=float(metadata["importance_score"]),
        embedding_model=metadata["embedding_model"],
        tags=json.loads(metadata.get("tags_json", "[]")),
        conversation_id=UUID(conversation_id) if conversation_id else None,
        metadata=json.loads(metadata.get("metadata_json", "{}")),
    )
