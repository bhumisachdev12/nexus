from uuid import UUID

from fastapi import APIRouter, HTTPException

from nexus.interfaces.api.v1.deps import ConversationRepositoryDep
from nexus.interfaces.api.v1.schemas.conversations import ConversationSummary, MessageOut

router = APIRouter(tags=["conversations"])


@router.get("/conversations", response_model=list[ConversationSummary])
async def list_conversations(
    repo: ConversationRepositoryDep, limit: int = 50, offset: int = 0
) -> list[ConversationSummary]:
    conversations = await repo.list_conversations(limit=limit, offset=offset)
    return [ConversationSummary(**vars(c)) for c in conversations]


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageOut])
async def get_conversation_messages(
    conversation_id: UUID,
    repo: ConversationRepositoryDep,
    limit: int | None = None,
    offset: int = 0,
) -> list[MessageOut]:
    conversation = await repo.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail=f"Conversation not found: {conversation_id}")

    messages = await repo.get_messages(conversation_id, limit=limit, offset=offset)
    return [
        MessageOut(id=m.id, role=m.role.value, content=m.content, created_at=m.created_at)
        for m in messages
    ]
