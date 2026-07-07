from pathlib import Path

from nexus.core.exceptions import PromptNotFoundError


class FilePromptLoader:
    """PromptLoader implementation reading plain text files from a root directory.

    `name` is a path relative to the root, e.g. `"agents/react_system.md"`
    maps to `{prompts_dir}/agents/react_system.md`.
    """

    def __init__(self, prompts_dir: str) -> None:
        self._root = Path(prompts_dir)

    def load(self, name: str) -> str:
        path = self._root / name
        if not path.is_file():
            raise PromptNotFoundError(name)
        return path.read_text()
