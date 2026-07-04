from collections import defaultdict


class FakeWorkingMemoryStore:
    """In-memory WorkingMemoryStore for unit tests."""

    def __init__(self) -> None:
        self._sessions: dict[str, list[str]] = defaultdict(list)

    async def get(self, session_id: str) -> list[str]:
        return list(self._sessions.get(session_id, []))

    async def append(self, session_id: str, item: str) -> None:
        self._sessions[session_id].append(item)

    async def clear(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)
