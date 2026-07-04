from typing import Protocol


class WorkingMemoryStore(Protocol):
    """Ephemeral, per-session scratch space — the current task's active context.

    Deliberately not embedded or vector-searched: working memory is "what's
    happening right now," not something recalled by similarity later. A
    session's items are meant to disappear when its task/conversation ends.
    """

    async def get(self, session_id: str) -> list[str]: ...

    async def append(self, session_id: str, item: str) -> None: ...

    async def clear(self, session_id: str) -> None: ...
