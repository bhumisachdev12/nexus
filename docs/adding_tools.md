# Adding a new tool

Nexus's tool system is built so a new capability — local, remote, or MCP-backed
— can be added **without modifying any existing file**. This document is for
anyone (including a future MCP integration) adding a tool.

The whole system rests on one Protocol:

```python
# src/nexus/core/ports/tool.py
class Tool(Protocol):
    spec: ToolSpec
    async def run(self, arguments: dict[str, Any]) -> Any: ...
```

If your tool has a `spec` attribute and an async `run()` method, it *is* a
Nexus tool. Nothing else — not `ToolRegistry`, not `ToolExecutor`, not any
future agent that calls tools — needs to know how your tool is implemented.

## Path 1: a stateless function (the common case)

Most tools are "take some arguments, do a thing, return a result." For these,
write a plain function and wrap it with `FunctionTool` — no class needed:

```python
# 1. Describe the tool
from nexus.core.entities.tool import ToolSpec

MY_TOOL_SPEC = ToolSpec(
    name="word_count",
    description="Count the words in a string.",
    category="text",                      # any string — not a fixed enum
    parameters_schema={
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
        "additionalProperties": False,
    },
    result_schema={
        "type": "object",
        "properties": {"count": {"type": "integer"}},
        "required": ["count"],
        "additionalProperties": False,
    },
    permissions=frozenset(),              # e.g. {"filesystem:read"} if it needs one
    timeout_seconds=5.0,
)

# 2. Implement it — sync or async, FunctionTool handles either
def _run(arguments: dict) -> dict:
    return {"count": len(arguments["text"].split())}

# 3. Wrap it
from nexus.infrastructure.tools.function_tool import FunctionTool
word_count_tool = FunctionTool(MY_TOOL_SPEC, _run)
```

A synchronous function is automatically offloaded to a thread
(`asyncio.to_thread`) so it never blocks the event loop — you don't need to
think about async at all for simple tools. If you'd rather write `async def
_run(arguments): ...`, that works too; `FunctionTool` detects which kind you
gave it.

## Path 2: a stateful tool (config, connections, an MCP client, ...)

If your tool needs constructor arguments — a sandboxed root directory, an API
client, an MCP session — implement `Tool` directly instead of going through
`FunctionTool`. `FilesystemReadTool` (`src/nexus/infrastructure/tools/filesystem_tool.py`)
is the reference example:

```python
class MyStatefulTool:
    def __init__(self, some_config: str) -> None:
        self._config = some_config
        self.spec = MY_TOOL_SPEC   # can also be a module-level constant

    async def run(self, arguments: dict) -> dict:
        ...  # do the work, return the result, or raise on failure
```

**This is exactly the shape a future MCP-backed tool will take**: an MCP
adapter wraps an MCP client's `call_tool(...)`, builds a `ToolSpec` from the
MCP server's advertised schema (MCP tools already expose JSON Schema for
their inputs, which maps directly onto `parameters_schema`), and registers
the same way as any local tool below. No change to `ToolRegistry` or
`ToolExecutor` is required when that lands.

## Registering it

Add one line wherever tools get assembled (today: `infrastructure/tools/factory.py`):

```python
registry.register(word_count_tool)
# or, to give it a shorter name callers can also use:
registry.register(word_count_tool, aliases=["wc"])
```

That's it — `ToolExecutor` will now validate arguments against your schema,
enforce your declared permissions, apply your timeout, retry on transient
failures, and record metrics for your tool exactly like every built-in one.

## What you get for free from `ToolExecutor`

You don't need to implement any of this yourself — just raise a normal
exception on failure and let `ToolExecutor` do the rest:

- **Argument validation** against `parameters_schema` (via `jsonschema`) before your `run()` is ever called.
- **Result validation** against `result_schema` after it returns.
- **Permission checks** — if the caller passes `granted_permissions`, your `permissions` must be a subset or the call is rejected before `run()` runs.
- **Timeout** — enforced via `asyncio.wait_for(..., timeout=spec.timeout_seconds)`.
- **Retries** — transient failures (timeouts, unexpected exceptions) can be retried by the caller (`executor.execute(..., max_retries=N)`); validation/permission errors never are, since retrying them can't help.
- **Structured errors** — whatever you raise becomes a `ToolErrorInfo(code=..., message=...)` on the returned `ToolExecutionResult`, never a raw traceback.
- **Metrics** — every call (success or failure) is recorded in `ToolExecutor.metrics`, queryable per tool name.

## Conventions (not enforced, but expected)

- **`category`**: group related tools (`"computation"`, `"filesystem"`, `"datetime"`, `"utility"`, `"data"` are used by the built-ins). Pick an existing one if your tool fits, or introduce a new string if it doesn't — there's no registry of valid categories to update.
- **`permissions`**: use a `scope:action` shape (e.g. `"filesystem:read"`, `"network:outbound"`) so a caller can reason about what a granted-permissions set actually allows.
- **`version`**: bump it when a tool's contract (arguments/result shape) changes; `registry.register(tool, replace=True)` lets a new version overwrite an old registration under the same name.
- **Never use `eval()`/`exec()`** on tool arguments. See `calculator_tool.py` for the pattern (parse to an AST, walk a fixed whitelist of node types) if a tool needs to evaluate an expression.
