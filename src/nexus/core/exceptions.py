class NexusError(Exception):
    """Base class for domain/application errors raised anywhere in core."""


class ConversationNotFoundError(NexusError):
    def __init__(self, conversation_id: object) -> None:
        super().__init__(f"Conversation not found: {conversation_id}")
        self.conversation_id = conversation_id


class LLMProviderError(NexusError):
    """Raised by an LLMProvider adapter when the underlying model call fails."""


class EmbeddingProviderError(NexusError):
    """Raised by an EmbeddingProvider adapter when the underlying call fails."""
