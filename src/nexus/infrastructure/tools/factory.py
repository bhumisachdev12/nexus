from nexus.application.tools.tool_registry import ToolRegistry
from nexus.config.settings import Settings
from nexus.infrastructure.tools.calculator_tool import calculator_tool
from nexus.infrastructure.tools.clock_tool import clock_tool
from nexus.infrastructure.tools.filesystem_tool import FilesystemReadTool
from nexus.infrastructure.tools.json_formatter_tool import json_formatter_tool
from nexus.infrastructure.tools.uuid_tool import uuid_generator_tool


def build_default_registry(settings: Settings) -> ToolRegistry:
    """Register every built-in local tool.

    Adding an MCP-backed tool later means adding a `registry.register(...)`
    call here (or wherever MCP tools get discovered) — never a change to
    `ToolRegistry`/`ToolExecutor` themselves.
    """
    registry = ToolRegistry()
    registry.register(calculator_tool)
    registry.register(clock_tool)
    registry.register(uuid_generator_tool)
    registry.register(json_formatter_tool)
    registry.register(FilesystemReadTool(root_dir=settings.filesystem_tool_root))
    return registry
