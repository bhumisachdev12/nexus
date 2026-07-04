from nexus.application.chat.conversation_context import ConversationContextService
from nexus.application.chat.dto import SendMessageInput, SendMessageResult
from nexus.core.entities.conversation import Role
from nexus.core.ports.llm_provider import LLMProvider


class SendMessageUseCase:
    """Send one message and get back the full assistant reply (non-streaming)."""

    def __init__(self, context: ConversationContextService, llm_provider: LLMProvider) -> None:
        self._context = context
        self._llm_provider = llm_provider

    async def execute(self, input_data: SendMessageInput) -> SendMessageResult:
        conversation = await self._context.get_or_create(
            input_data.conversation_id,
            first_message_content=input_data.content,
            model_name=self._llm_provider.model_name,
        )
        history = await self._context.load_history(conversation.id)

        user_message = await self._context.append_message(
            conversation.id, Role.USER, input_data.content
        )

        reply_text = await self._llm_provider.chat([*history, user_message])

        assistant_message = await self._context.append_message(
            conversation.id, Role.ASSISTANT, reply_text
        )

        return SendMessageResult(conversation_id=conversation.id, message=assistant_message)
