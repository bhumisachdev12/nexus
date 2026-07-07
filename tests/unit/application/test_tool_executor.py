import pytest

from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
from tests.fakes.tool import FakeTool, make_spec


def _executor_with(tool) -> ToolExecutor:
    registry = ToolRegistry()
    registry.register(tool)
    return ToolExecutor(registry)


@pytest.mark.asyncio
async def test_successful_execution_returns_output_and_metadata() -> None:
    tool = FakeTool(make_spec(name="fake"), result={"value": 42})
    executor = _executor_with(tool)

    result = await executor.execute("fake", {})

    assert result.success is True
    assert result.output == {"value": 42}
    assert result.error is None
    assert result.tool_name == "fake"
    assert result.latency_ms >= 0
    assert result.execution_id is not None


@pytest.mark.asyncio
async def test_unknown_tool_returns_not_found_error() -> None:
    executor = ToolExecutor(ToolRegistry())

    result = await executor.execute("missing", {})

    assert result.success is False
    assert result.error.code == "not_found"


@pytest.mark.asyncio
async def test_disabled_tool_returns_disabled_error() -> None:
    tool = FakeTool(make_spec(name="fake"))
    registry = ToolRegistry()
    registry.register(tool)
    registry.disable("fake")
    executor = ToolExecutor(registry)

    result = await executor.execute("fake", {})

    assert result.success is False
    assert result.error.code == "disabled"


@pytest.mark.asyncio
async def test_invalid_arguments_return_validation_error_without_calling_tool() -> None:
    spec = make_spec(
        name="fake",
        parameters_schema={
            "type": "object",
            "properties": {"n": {"type": "integer"}},
            "required": ["n"],
        },
    )
    tool = FakeTool(spec)
    executor = _executor_with(tool)

    result = await executor.execute("fake", {"n": "not an integer"})

    assert result.success is False
    assert result.error.code == "validation_error"
    assert tool.call_count == 0


@pytest.mark.asyncio
async def test_invalid_result_is_reported_as_result_validation_error() -> None:
    spec = make_spec(
        name="fake",
        result_schema={
            "type": "object",
            "properties": {"n": {"type": "integer"}},
            "required": ["n"],
        },
    )
    tool = FakeTool(spec, result={"n": "not an integer"})
    executor = _executor_with(tool)

    result = await executor.execute("fake", {})

    assert result.success is False
    assert result.error.code == "result_validation_error"


@pytest.mark.asyncio
async def test_missing_permission_is_denied_without_calling_tool() -> None:
    tool = FakeTool(make_spec(name="fake", permissions=frozenset({"filesystem:write"})))
    executor = _executor_with(tool)

    result = await executor.execute("fake", {}, granted_permissions=frozenset({"filesystem:read"}))

    assert result.success is False
    assert result.error.code == "permission_denied"
    assert tool.call_count == 0


@pytest.mark.asyncio
async def test_sufficient_permission_allows_execution() -> None:
    tool = FakeTool(make_spec(name="fake", permissions=frozenset({"filesystem:read"})))
    executor = _executor_with(tool)

    result = await executor.execute(
        "fake", {}, granted_permissions=frozenset({"filesystem:read", "filesystem:write"})
    )

    assert result.success is True


@pytest.mark.asyncio
async def test_none_granted_permissions_skips_permission_checks() -> None:
    tool = FakeTool(make_spec(name="fake", permissions=frozenset({"filesystem:write"})))
    executor = _executor_with(tool)

    result = await executor.execute("fake", {}, granted_permissions=None)

    assert result.success is True


@pytest.mark.asyncio
async def test_slow_tool_times_out() -> None:
    tool = FakeTool(make_spec(name="fake", timeout_seconds=0.05), sleep_seconds=1.0)
    executor = _executor_with(tool)

    result = await executor.execute("fake", {})

    assert result.success is False
    assert result.error.code == "timeout"


@pytest.mark.asyncio
async def test_unexpected_exception_is_wrapped_as_execution_failed() -> None:
    tool = FakeTool(make_spec(name="fake"), raise_exc=ValueError("boom"))
    executor = _executor_with(tool)

    result = await executor.execute("fake", {})

    assert result.success is False
    assert result.error.code == "execution_failed"
    assert "boom" in result.error.message


@pytest.mark.asyncio
async def test_retries_transient_failure_until_success() -> None:
    tool = FakeTool(make_spec(name="fake"), fail_times=2, result={"ok": True})
    registry = ToolRegistry()
    registry.register(tool)
    executor = ToolExecutor(registry, retry_backoff_seconds=0.0)

    result = await executor.execute("fake", {}, max_retries=2)

    assert result.success is True
    assert tool.call_count == 3


@pytest.mark.asyncio
async def test_exhausting_retries_still_fails() -> None:
    tool = FakeTool(make_spec(name="fake"), fail_times=5)
    registry = ToolRegistry()
    registry.register(tool)
    executor = ToolExecutor(registry, retry_backoff_seconds=0.0)

    result = await executor.execute("fake", {}, max_retries=1)

    assert result.success is False
    assert result.error.code == "execution_failed"
    assert tool.call_count == 2


@pytest.mark.asyncio
async def test_validation_errors_are_never_retried() -> None:
    spec = make_spec(
        name="fake",
        parameters_schema={
            "type": "object",
            "properties": {"n": {"type": "integer"}},
            "required": ["n"],
        },
    )
    tool = FakeTool(spec)
    registry = ToolRegistry()
    registry.register(tool)
    executor = ToolExecutor(registry, retry_backoff_seconds=0.0)

    await executor.execute("fake", {}, max_retries=3)

    assert tool.call_count == 0


@pytest.mark.asyncio
async def test_metrics_are_recorded_for_both_success_and_failure() -> None:
    tool = FakeTool(make_spec(name="fake"))
    registry = ToolRegistry()
    registry.register(tool)
    executor = ToolExecutor(registry)

    await executor.execute("fake", {})
    await executor.execute("missing-tool", {})

    fake_snapshot = executor.metrics.snapshot("fake")
    assert fake_snapshot.execution_count == 1
    assert fake_snapshot.success_count == 1

    missing_snapshot = executor.metrics.snapshot("missing-tool")
    assert missing_snapshot.execution_count == 1
    assert missing_snapshot.failure_count == 1
