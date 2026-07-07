from datetime import UTC, datetime
from uuid import uuid4

from nexus.application.memory.memory_mappers import (
    memory_record_to_metadata,
    metadata_to_memory_record,
)
from nexus.core.entities.memory import MemoryRecord, MemoryType


def test_round_trips_all_fields_including_conversation_id() -> None:
    record = MemoryRecord(
        id=uuid4(),
        memory_type=MemoryType.SEMANTIC,
        content="the sky is blue",
        source="chat",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        importance_score=0.75,
        embedding_model="nomic-embed-text",
        tags=["fact", "color"],
        conversation_id=uuid4(),
    )

    metadata = memory_record_to_metadata(record)
    restored = metadata_to_memory_record(str(record.id), record.content, metadata)

    assert restored == record


def test_omits_conversation_id_key_when_none() -> None:
    record = MemoryRecord(
        id=uuid4(),
        memory_type=MemoryType.PROCEDURAL,
        content="always ask before deleting files",
        source="user",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        conversation_id=None,
    )

    metadata = memory_record_to_metadata(record)

    assert "conversation_id" not in metadata
    restored = metadata_to_memory_record(str(record.id), record.content, metadata)
    assert restored.conversation_id is None


def test_tags_round_trip_through_json_encoding() -> None:
    record = MemoryRecord(
        id=uuid4(),
        memory_type=MemoryType.EPISODIC,
        content="had a long conversation about plans",
        source="chat",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        tags=["planning", "long-term"],
    )

    metadata = memory_record_to_metadata(record)

    assert isinstance(metadata["tags_json"], str)
    restored = metadata_to_memory_record(str(record.id), record.content, metadata)
    assert restored.tags == ["planning", "long-term"]


def test_generic_metadata_dict_round_trips() -> None:
    record = MemoryRecord(
        id=uuid4(),
        memory_type=MemoryType.SEMANTIC,
        content="chunk text",
        source="document",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        metadata={"page": 3, "section": "Introduction", "chunk_index": 0},
    )

    metadata = memory_record_to_metadata(record)

    assert isinstance(metadata["metadata_json"], str)
    restored = metadata_to_memory_record(str(record.id), record.content, metadata)
    assert restored.metadata == {"page": 3, "section": "Introduction", "chunk_index": 0}


def test_metadata_defaults_to_empty_dict_when_absent() -> None:
    record = MemoryRecord(
        id=uuid4(),
        memory_type=MemoryType.EPISODIC,
        content="plain memory",
        source="chat",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    metadata = memory_record_to_metadata(record)
    restored = metadata_to_memory_record(str(record.id), record.content, metadata)

    assert restored.metadata == {}
