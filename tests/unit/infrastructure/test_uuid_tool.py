from uuid import UUID

import pytest

from nexus.infrastructure.tools.uuid_tool import uuid_generator_tool


@pytest.mark.asyncio
async def test_generates_a_valid_v4_uuid() -> None:
    output = await uuid_generator_tool.run({})

    parsed = UUID(output["uuid"])
    assert parsed.version == 4


@pytest.mark.asyncio
async def test_generates_a_different_uuid_each_call() -> None:
    first = await uuid_generator_tool.run({})
    second = await uuid_generator_tool.run({})

    assert first["uuid"] != second["uuid"]
