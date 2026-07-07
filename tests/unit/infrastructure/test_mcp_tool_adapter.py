import pytest

from nexus.infrastructure.mcp.adapters.tool_adapter import MCPToolAdapter
from nexus.infrastructure.mcp.models import MCPToolDescriptor
from tests.fakes.mcp_client import FakeMCPClient


def _descriptor() -> MCPToolDescriptor:
    return MCPToolDescriptor(
        name="create_issue",
        description="Create a GitHub issue",
        input_schema={"type": "object", "properties": {"title": {"type": "string"}}},
    )


def test_spec_uses_qualified_name_and_mcp_category() -> None:
    client = FakeMCPClient("github")
    adapter = MCPToolAdapter("github", _descriptor(), client)

    assert adapter.spec.name == "github.create_issue"
    assert adapter.spec.category == "mcp"
    assert adapter.spec.description == "Create a GitHub issue"
    assert adapter.spec.parameters_schema == _descriptor().input_schema
    assert adapter.spec.permissions == frozenset({"mcp:github"})


@pytest.mark.asyncio
async def test_run_delegates_to_client_call_tool_with_unqualified_name() -> None:
    client = FakeMCPClient("github")
    adapter = MCPToolAdapter("github", _descriptor(), client)

    result = await adapter.run({"title": "bug report"})

    assert result == {"text": "called create_issue"}
    assert client.call_log == [("create_issue", {"title": "bug report"})]
