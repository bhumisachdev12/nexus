from typing import Protocol


class PromptLoader(Protocol):
    """Loads a named prompt template from wherever prompts are stored.

    Deliberately thin: templates are plain text with simple placeholder
    substitution done by the caller (e.g. `agents/graph/nodes/think.py`),
    not a templating engine. Swapping file-based storage for a database or
    a remote prompt-management service later is a new adapter, not a
    change to anything that calls `load()`.
    """

    def load(self, name: str) -> str: ...
