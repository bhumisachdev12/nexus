from dataclasses import dataclass, field

from nexus.core.entities.tool import ToolSpec
from nexus.core.exceptions import ToolAlreadyRegisteredError, ToolDisabledError, ToolNotFoundError
from nexus.core.ports.tool import Tool


@dataclass
class _RegisteredTool:
    tool: Tool
    enabled: bool = True
    aliases: frozenset[str] = field(default_factory=frozenset)


class ToolRegistry:
    """Registration, lookup, aliasing, enable/disable, and discovery for Tools.

    Holds only `Tool` port implementations — an MCP-backed tool registers
    through the exact same `register()` call as a local Python one, which
    is what lets MCP support land later with no change to this class.
    """

    def __init__(self) -> None:
        self._tools: dict[str, _RegisteredTool] = {}
        self._aliases: dict[str, str] = {}

    def register(
        self, tool: Tool, *, aliases: list[str] | None = None, replace: bool = False
    ) -> None:
        """Add a tool. `replace=True` lets a newer version overwrite an existing name."""
        name = tool.spec.name
        if name in self._tools and not replace:
            raise ToolAlreadyRegisteredError(name)

        self._tools[name] = _RegisteredTool(tool=tool, aliases=frozenset(aliases or []))
        for alias in aliases or []:
            self._aliases[alias] = name

    def get(self, name_or_alias: str) -> Tool:
        entry = self._entry(name_or_alias)
        if not entry.enabled:
            raise ToolDisabledError(self._canonical_name(name_or_alias))
        return entry.tool

    def unregister(self, name: str) -> None:
        """Remove a tool entirely (not just disable it) — e.g. an MCP server going away."""
        canonical = self._canonical_name(name)
        entry = self._entry(canonical)
        for alias in entry.aliases:
            self._aliases.pop(alias, None)
        del self._tools[canonical]

    def enable(self, name: str) -> None:
        self._entry(name).enabled = True

    def disable(self, name: str) -> None:
        self._entry(name).enabled = False

    def is_enabled(self, name_or_alias: str) -> bool:
        return self._entry(name_or_alias).enabled

    def list_tools(
        self, *, category: str | None = None, enabled_only: bool = True
    ) -> list[ToolSpec]:
        """Capability listing — what can currently be called, optionally by category."""
        return [
            entry.tool.spec
            for entry in self._tools.values()
            if (entry.enabled or not enabled_only)
            and (category is None or entry.tool.spec.category == category)
        ]

    def list_categories(self) -> list[str]:
        return sorted({entry.tool.spec.category for entry in self._tools.values()})

    def find(self, query: str) -> list[ToolSpec]:
        """Substring search over name/description — the runtime discovery entrypoint."""
        query_lower = query.lower()
        return [
            entry.tool.spec
            for entry in self._tools.values()
            if query_lower in entry.tool.spec.name.lower()
            or query_lower in entry.tool.spec.description.lower()
        ]

    def _canonical_name(self, name_or_alias: str) -> str:
        return self._aliases.get(name_or_alias, name_or_alias)

    def _entry(self, name_or_alias: str) -> _RegisteredTool:
        canonical = self._canonical_name(name_or_alias)
        entry = self._tools.get(canonical)
        if entry is None:
            raise ToolNotFoundError(name_or_alias)
        return entry
