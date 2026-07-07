import ast
import operator
from typing import Any

from nexus.core.entities.tool import ToolSpec
from nexus.infrastructure.tools.function_tool import FunctionTool

_BINARY_OPS: dict[type, Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPS: dict[type, Any] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def evaluate_expression(expression: str) -> float:
    """Evaluate basic arithmetic safely — deliberately not `eval()`.

    Parses to an AST and only ever walks numeric literals plus a fixed
    whitelist of arithmetic operators; any `Name`, `Call`, `Attribute`, or
    other node type is rejected, so there's no code-injection surface
    regardless of what string is passed in.
    """
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"Invalid expression: {exc}") from exc
    return _eval_node(tree.body)


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPS:
        return _BINARY_OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError(f"Unsupported expression element: {ast.dump(node)}")


CALCULATOR_SPEC = ToolSpec(
    name="calculator",
    description="Evaluate a basic arithmetic expression (+, -, *, /, //, %, **).",
    category="computation",
    parameters_schema={
        "type": "object",
        "properties": {"expression": {"type": "string"}},
        "required": ["expression"],
        "additionalProperties": False,
    },
    result_schema={
        "type": "object",
        "properties": {"result": {"type": "number"}},
        "required": ["result"],
        "additionalProperties": False,
    },
    timeout_seconds=5.0,
)


def _run(arguments: dict[str, Any]) -> dict[str, Any]:
    return {"result": evaluate_expression(arguments["expression"])}


calculator_tool = FunctionTool(CALCULATOR_SPEC, _run)
