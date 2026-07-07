import threading

import pytest

from nexus.infrastructure.tools.function_tool import FunctionTool
from tests.fakes.tool import make_spec


@pytest.mark.asyncio
async def test_wraps_sync_function_and_runs_off_the_event_loop_thread() -> None:
    main_thread = threading.current_thread()
    seen_thread = None

    def sync_fn(arguments: dict) -> dict:
        nonlocal seen_thread
        seen_thread = threading.current_thread()
        return {"doubled": arguments["n"] * 2}

    tool = FunctionTool(make_spec(name="doubler"), sync_fn)

    result = await tool.run({"n": 5})

    assert result == {"doubled": 10}
    assert seen_thread != main_thread


@pytest.mark.asyncio
async def test_wraps_async_function() -> None:
    async def async_fn(arguments: dict) -> dict:
        return {"doubled": arguments["n"] * 2}

    tool = FunctionTool(make_spec(name="doubler"), async_fn)

    result = await tool.run({"n": 5})

    assert result == {"doubled": 10}


@pytest.mark.asyncio
async def test_exceptions_from_the_wrapped_function_propagate() -> None:
    def sync_fn(_arguments: dict) -> dict:
        raise ValueError("bad input")

    tool = FunctionTool(make_spec(name="broken"), sync_fn)

    with pytest.raises(ValueError, match="bad input"):
        await tool.run({})
