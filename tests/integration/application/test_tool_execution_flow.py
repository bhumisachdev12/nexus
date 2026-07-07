from pathlib import Path

import pytest

from nexus.application.tools.tool_executor import ToolExecutor
from nexus.config.settings import Settings
from nexus.infrastructure.tools.factory import build_default_registry


@pytest.fixture
def executor(tmp_path: Path) -> ToolExecutor:
    settings = Settings(filesystem_tool_root=str(tmp_path / "workspace"))
    registry = build_default_registry(settings)
    return ToolExecutor(registry)


@pytest.mark.asyncio
async def test_calculator_executes_through_the_full_stack(executor: ToolExecutor) -> None:
    result = await executor.execute("calculator", {"expression": "6 * 7"})

    assert result.success is True
    assert result.output == {"result": 42}


@pytest.mark.asyncio
async def test_clock_executes_through_the_full_stack(executor: ToolExecutor) -> None:
    result = await executor.execute("clock", {})

    assert result.success is True
    assert "iso8601" in result.output


@pytest.mark.asyncio
async def test_uuid_generator_executes_through_the_full_stack(executor: ToolExecutor) -> None:
    result = await executor.execute("uuid_generator", {})

    assert result.success is True
    assert "uuid" in result.output


@pytest.mark.asyncio
async def test_json_formatter_executes_through_the_full_stack(executor: ToolExecutor) -> None:
    result = await executor.execute("json_formatter", {"json_string": '{"a": 1}'})

    assert result.success is True
    assert "a" in result.output["formatted"]


@pytest.mark.asyncio
async def test_filesystem_read_executes_through_the_full_stack(
    executor: ToolExecutor, tmp_path: Path
) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "hello.txt").write_text("hi there")

    result = await executor.execute("filesystem_read", {"path": "hello.txt"})

    assert result.success is True
    assert result.output["content"] == "hi there"


@pytest.mark.asyncio
async def test_registry_lists_all_five_built_in_tools(tmp_path: Path) -> None:
    settings = Settings(filesystem_tool_root=str(tmp_path / "workspace"))
    registry = build_default_registry(settings)

    names = {spec.name for spec in registry.list_tools()}

    assert names == {
        "calculator",
        "clock",
        "uuid_generator",
        "json_formatter",
        "filesystem_read",
    }


@pytest.mark.asyncio
async def test_invalid_calculator_expression_fails_cleanly_end_to_end(
    executor: ToolExecutor,
) -> None:
    result = await executor.execute("calculator", {"expression": "__import__('os')"})

    assert result.success is False
    assert result.error.code == "execution_failed"
