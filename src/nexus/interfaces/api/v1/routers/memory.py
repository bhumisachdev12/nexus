from fastapi import APIRouter

from nexus.core.entities.memory import MemoryType
from nexus.interfaces.api.v1.deps import MemoryManagerDep
from nexus.interfaces.api.v1.schemas.memory import MemoryRecordOut

router = APIRouter(tags=["memory"])


@router.get("/memory", response_model=list[MemoryRecordOut])
async def browse_or_search_memory(
    memory_manager: MemoryManagerDep,
    query: str | None = None,
    memory_type: str | None = None,
    limit: int = 50,
) -> list[MemoryRecordOut]:
    """`query` set -> similarity search via `MemoryManager.retrieve()` (same
    ranking chat/agents use); unset -> a plain browse via `list_all()`.
    Neither path adds any retrieval logic beyond what already exists.
    """
    types = [MemoryType(memory_type)] if memory_type else None

    if query:
        ranked = await memory_manager.retrieve(query, memory_types=types, top_k=limit)
        records = [r.record for r in ranked]
    else:
        records = await memory_manager.list_all(memory_types=types, limit=limit)

    return [
        MemoryRecordOut(
            id=str(r.id),
            memory_type=r.memory_type.value,
            content=r.content,
            source=r.source,
            created_at=r.created_at,
            importance_score=r.importance_score,
            tags=r.tags,
            conversation_id=r.conversation_id,
            metadata=r.metadata,
        )
        for r in records
    ]


@router.delete("/memory/{memory_id}", status_code=204)
async def delete_memory(memory_id: str, memory_manager: MemoryManagerDep) -> None:
    await memory_manager.delete(memory_id)
