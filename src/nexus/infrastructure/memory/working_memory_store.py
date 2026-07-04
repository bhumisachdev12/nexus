from collections import defaultdict


class InMemoryWorkingMemoryStore:
    """WorkingMemoryStore implementation living entirely in process memory.

    No persistence on purpose — working memory is scoped to a session's
    lifetime, and if the process restarts that context should indeed be
    gone. Each session is capped at `max_items` (oldest dropped first) so
    an unbounded task can't grow this without limit.
    """

    def __init__(self, max_items: int = 50) -> None:
        self._max_items = max_items
        self._sessions: dict[str, list[str]] = defaultdict(list)

    async def get(self, session_id: str) -> list[str]:
        return list(self._sessions.get(session_id, []))

    async def append(self, session_id: str, item: str) -> None:
        items = self._sessions[session_id]
        items.append(item)
        if len(items) > self._max_items:
            del items[: len(items) - self._max_items]

    async def clear(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)
