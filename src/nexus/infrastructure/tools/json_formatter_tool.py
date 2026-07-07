import json
from typing import Any

from nexus.core.entities.tool import ToolSpec
from nexus.infrastructure.tools.function_tool import FunctionTool

JSON_FORMATTER_SPEC = ToolSpec(
    name="json_formatter",
    description="Pretty-print (or minify) a JSON string.",
    category="data",
    parameters_schema={
        "type": "object",
        "properties": {
            "json_string": {"type": "string"},
            "indent": {"type": "integer", "minimum": 0, "maximum": 8},
        },
        "required": ["json_string"],
        "additionalProperties": False,
    },
    result_schema={
        "type": "object",
        "properties": {"formatted": {"type": "string"}},
        "required": ["formatted"],
        "additionalProperties": False,
    },
    timeout_seconds=5.0,
)


def _run(arguments: dict[str, Any]) -> dict[str, Any]:
    parsed = json.loads(arguments["json_string"])
    indent = arguments.get("indent", 2)
    return {"formatted": json.dumps(parsed, indent=indent, sort_keys=True)}


json_formatter_tool = FunctionTool(JSON_FORMATTER_SPEC, _run)
