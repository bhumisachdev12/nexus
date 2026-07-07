from dataclasses import dataclass, field
from typing import Any
from uuid import UUID


@dataclass(frozen=True)
class ToolSpec:
    """The complete, static description of a tool — what every tool must expose.

    `category` and `permissions` are deliberately plain strings rather than
    closed enums: third-party tools need to introduce new categories and
    permission scopes without modifying this file (see docs/adding_tools.md).
    """

    name: str
    description: str
    category: str
    parameters_schema: dict[str, Any]
    result_schema: dict[str, Any]
    version: str = "1.0.0"
    permissions: frozenset[str] = field(default_factory=frozenset)
    timeout_seconds: float = 30.0


@dataclass
class ToolErrorInfo:
    """A structured (not just a string) error, categorized by `code`."""

    code: str
    message: str


@dataclass
class ToolExecutionResult:
    execution_id: UUID
    tool_name: str
    success: bool
    output: Any | None = None
    error: ToolErrorInfo | None = None
    latency_ms: float = 0.0
