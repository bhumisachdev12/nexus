from datetime import UTC, datetime
from typing import Any

from nexus.core.entities.tool import ToolSpec
from nexus.infrastructure.tools.function_tool import FunctionTool

CLOCK_SPEC = ToolSpec(
    name="clock",
    description="Return the current date and time in UTC, ISO-8601 formatted.",
    category="datetime",
    parameters_schema={"type": "object", "properties": {}, "additionalProperties": False},
    result_schema={
        "type": "object",
        "properties": {"iso8601": {"type": "string"}},
        "required": ["iso8601"],
        "additionalProperties": False,
    },
    timeout_seconds=2.0,
)


def _run(_arguments: dict[str, Any]) -> dict[str, Any]:
    return {"iso8601": datetime.now(UTC).isoformat()}


clock_tool = FunctionTool(CLOCK_SPEC, _run)
