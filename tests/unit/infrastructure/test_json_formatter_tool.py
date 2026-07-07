import json

import pytest

from nexus.infrastructure.tools.json_formatter_tool import json_formatter_tool


@pytest.mark.asyncio
async def test_pretty_prints_with_default_indent() -> None:
    output = await json_formatter_tool.run({"json_string": '{"b": 1, "a": 2}'})

    assert json.loads(output["formatted"]) == {"a": 2, "b": 1}
    assert output["formatted"] == '{\n  "a": 2,\n  "b": 1\n}'


@pytest.mark.asyncio
async def test_respects_custom_indent() -> None:
    output = await json_formatter_tool.run({"json_string": "{}", "indent": 4})

    assert output["formatted"] == "{}"


@pytest.mark.asyncio
async def test_invalid_json_raises() -> None:
    with pytest.raises(json.JSONDecodeError):
        await json_formatter_tool.run({"json_string": "{not valid json"})
