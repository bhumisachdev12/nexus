import asyncio
from pathlib import Path
from typing import Any

from nexus.core.entities.tool import ToolSpec

FILESYSTEM_READ_SPEC = ToolSpec(
    name="filesystem_read",
    description="Read a text file's contents from within an allowed root directory.",
    category="filesystem",
    parameters_schema={
        "type": "object",
        "properties": {"path": {"type": "string"}},
        "required": ["path"],
        "additionalProperties": False,
    },
    result_schema={
        "type": "object",
        "properties": {
            "content": {"type": "string"},
            "truncated": {"type": "boolean"},
        },
        "required": ["content", "truncated"],
        "additionalProperties": False,
    },
    permissions=frozenset({"filesystem:read"}),
    timeout_seconds=10.0,
)


class FilesystemReadTool:
    """Read-only filesystem access, confined to a configured root directory.

    Holds config (the sandbox root), so it implements `Tool` directly
    rather than going through `FunctionTool` — the pattern to reach for
    whenever a tool needs more than a stateless function.
    """

    def __init__(self, root_dir: str, max_bytes: int = 100_000) -> None:
        self._root = Path(root_dir).resolve()
        self._root.mkdir(parents=True, exist_ok=True)
        self._max_bytes = max_bytes
        self.spec = FILESYSTEM_READ_SPEC

    async def run(self, arguments: dict[str, Any]) -> dict[str, Any]:
        target = (self._root / arguments["path"]).resolve()
        if not target.is_relative_to(self._root):
            raise ValueError("Path escapes the allowed root directory")
        if not target.is_file():
            raise FileNotFoundError(f"No such file: {arguments['path']}")

        content = await asyncio.to_thread(target.read_text)
        truncated = len(content) > self._max_bytes
        return {"content": content[: self._max_bytes], "truncated": truncated}
