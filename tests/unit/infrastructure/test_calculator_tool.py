import pytest

from nexus.infrastructure.tools.calculator_tool import calculator_tool, evaluate_expression


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("2 + 3", 5),
        ("2 + 3 * 4", 14),
        ("(2 + 3) * 4", 20),
        ("10 / 4", 2.5),
        ("10 // 4", 2),
        ("10 % 3", 1),
        ("2 ** 8", 256),
        ("-5 + 3", -2),
    ],
)
def test_evaluates_basic_arithmetic(expression: str, expected: float) -> None:
    assert evaluate_expression(expression) == expected


@pytest.mark.parametrize(
    "expression",
    [
        "__import__('os').system('echo pwned')",
        "().__class__.__bases__[0]",
        "open('/etc/passwd').read()",
        "[x for x in range(10)]",
        "a + 1",
        "1; 2",
    ],
)
def test_rejects_anything_beyond_arithmetic(expression: str) -> None:
    with pytest.raises(ValueError):
        evaluate_expression(expression)


@pytest.mark.asyncio
async def test_tool_run_returns_result_dict() -> None:
    output = await calculator_tool.run({"expression": "1 + 1"})

    assert output == {"result": 2}
