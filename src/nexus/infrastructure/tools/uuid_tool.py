from typing import Any
from uuid import uuid4

from nexus.core.entities.tool import ToolSpec
from nexus.infrastructure.tools.function_tool import FunctionTool

UUID_GENERATOR_SPEC = ToolSpec(
    name="uuid_generator",
    description="Generate a random UUID (version 4).",
    category="utility",
    parameters_schema={"type": "object", "properties": {}, "additionalProperties": False},
    result_schema={
        "type": "object",
        "properties": {"uuid": {"type": "string"}},
        "required": ["uuid"],
        "additionalProperties": False,
    },
    timeout_seconds=2.0,
)


def _run(_arguments: dict[str, Any]) -> dict[str, Any]:
    return {"uuid": str(uuid4())}


uuid_generator_tool = FunctionTool(UUID_GENERATOR_SPEC, _run)
