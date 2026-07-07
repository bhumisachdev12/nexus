from datetime import datetime

import pytest

from nexus.infrastructure.tools.clock_tool import clock_tool


@pytest.mark.asyncio
async def test_returns_iso8601_utc_timestamp() -> None:
    output = await clock_tool.run({})

    assert "iso8601" in output
    parsed = datetime.fromisoformat(output["iso8601"])
    assert parsed.tzinfo is not None
