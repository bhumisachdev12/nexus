# MCP (Model Context Protocol) integration

Nexus can use tools exposed by any MCP server — local (stdio) today, remote
(HTTP/WebSocket) later — without the rest of the codebase knowing MCP exists.
MCP is infrastructure, not a new application layer: it plugs into the tool
system built in Phase 3 (see [`docs/adding_tools.md`](adding_tools.md))
through the exact same `Tool` port every local tool already implements.

## Architecture

```
Application code (future agents, chat, etc.)
        │
        ▼
   Tool port (core/ports/tool.py)      ← the only thing application code knows about
        │
        ▼
   ToolExecutor (application/tools/)   ← validation, permissions, timeout, retries, metrics
        │
        ├──▶ Local Tool (FunctionTool, FilesystemReadTool, ...)
        │
        └──▶ MCPToolAdapter (infrastructure/mcp/adapters/tool_adapter.py)
                     │
                     ▼
                MCPClient (infrastructure/mcp/client.py)      ← connection lifecycle, reconnect, health
                     │
                     ▼
                MCPSession (infrastructure/mcp/session.py)    ← handshake, discovery, tool calls
                     │
                     ▼
                MCPTransport (infrastructure/mcp/transport.py) ← stdio today; HTTP/WebSocket later
```

`ToolExecutor` never branches on "is this MCP or local" — there is no such
branch anywhere in `application/`. `MCPToolAdapter` satisfies the `Tool`
Protocol (a `spec` attribute and an async `run()`), so from `ToolExecutor`'s
point of view it's just another tool. That's what requirement 6 in this
phase ("no special cases") means concretely: grep `application/` for `mcp`
and you'll find nothing.

`MCPRegistry` (`infrastructure/mcp/registry.py`) is the seam between the two
worlds — it's the only class that constructs an `MCPToolAdapter` and calls
`ToolRegistry.register()`/`unregister()` on it. Everything below
`MCPRegistry` in the diagram is MCP-specific; everything above it has no
idea MCP exists.

## Adding a server

No MCP server is connected by default — `Container.mcp_registry` starts
empty (see `config/container.py`), since Phase 4 explicitly does not connect
to any real server (GitHub, filesystem, browser, VS Code, ...) yet. Wiring
one up is a few lines, typically from wherever your app does startup
(e.g. a FastAPI lifespan handler, once real server configuration exists):

```python
from nexus.infrastructure.mcp.client import MCPClient
from nexus.infrastructure.mcp.transport import StdioTransport

client = MCPClient(
    "github",
    transport_factory=lambda: StdioTransport(command=["npx", "-y", "@modelcontextprotocol/server-github"]),
)
await container.mcp_registry.add_server("github", client)
```

`add_server` connects the client, performs the `initialize` handshake,
verifies the server advertises the `tools` capability (raises
`MCPUnsupportedCapabilityError` otherwise), discovers its tools, and
registers each one into `container.tool_registry` under a qualified name:
`"github.create_issue"`, `"github.list_issues"`, etc. Namespacing by server
name means two servers can each expose a tool called the same thing without
colliding.

To stop using a server: `await container.mcp_registry.remove_server("github")`
— this unregisters its tools from `ToolRegistry` and disconnects the client.

To pick up new/removed tools on an already-connected server (the server's
capabilities changed, or it was restarted with a different tool set):
`await container.mcp_registry.sync_tools("github")`.

## Adding a transport

`transport.py` defines `MCPTransport` as a `Protocol`:

```python
class MCPTransport(Protocol):
    async def connect(self) -> None: ...
    async def send_request(self, method: str, params: dict) -> dict: ...
    async def close(self) -> None: ...
    @property
    def is_connected(self) -> bool: ...
```

`StdioTransport` (subprocess + newline-delimited JSON-RPC) is the only
implementation today. Adding HTTP or WebSocket support means writing a new
class satisfying this same Protocol — e.g. `HttpTransport` would POST each
JSON-RPC request to a URL (or open an SSE stream for server-initiated
messages, per the MCP HTTP transport spec), and `WebSocketTransport` would
send/receive JSON-RPC frames over an open socket. Neither `MCPSession`,
`MCPClient`, nor `MCPRegistry` would need to change — they only ever call
`transport.send_request(...)`, never anything transport-specific. Pass the
new transport to `MCPClient` via its `transport_factory` argument, same as
`StdioTransport` is passed today.

## Lifecycle

1. **Connect**: `MCPClient.connect()` builds a fresh `MCPTransport` (via the
   factory), calls `transport.connect()`, then performs the `initialize`
   JSON-RPC handshake through a new `MCPSession`. Fails fast
   (`MCPUnsupportedCapabilityError`) if the server doesn't support `tools`.
2. **Discovery**: `MCPClient.discover_tools()` calls `tools/list`; malformed
   descriptors (missing `name`/`inputSchema`) raise `MCPMalformedSchemaError`
   rather than silently registering a broken tool.
3. **Registration**: `MCPRegistry.sync_tools()` wraps each descriptor in an
   `MCPToolAdapter` and registers it into `ToolRegistry` (with `replace=True`,
   so re-syncing safely overwrites prior versions of the same tool).
4. **Invocation**: happens through `ToolExecutor.execute(...)` exactly like
   a local tool — argument validation, permission checks (each MCP tool
   requires an `"mcp:{server_name}"` permission), the executor's own
   timeout, and retries all apply unchanged.
5. **Disconnect after drop**: if a call fails with a connection-level error
   mid-session, `MCPClient` automatically rebuilds the transport and session
   once (`_reconnect`) before giving up. This is separate from — and
   composes with — `ToolExecutor`'s own retry mechanism: a caller passing
   `max_retries > 0` to `executor.execute(...)` gets additional attempts on
   top of `MCPClient`'s single internal reconnect.
6. **Health checks**: `MCPClient.health_check()` (a lightweight `ping`) and
   `MCPRegistry.health_check_all()` (across every connected server) are
   ready for a future monitoring/dashboard endpoint — Phase 4 doesn't expose
   one, mirroring Phase 2/3's precedent of building internal subsystems
   without adding HTTP surface until something actually consumes them.
7. **Removal**: `MCPRegistry.remove_server()` unregisters every tool it
   added and disconnects the client (closing the transport / killing the
   subprocess for `StdioTransport`).

## Error handling

Every MCP-specific failure mode maps to its own exception in
`infrastructure/mcp/models.py`: `MCPConnectionError` (disconnected/reconnect
failed), `MCPMalformedSchemaError` (bad tool descriptor),
`MCPTimeoutError` (a request exceeded its timeout), `MCPToolExecutionError`
(the server reported `isError: true`), `MCPUnsupportedCapabilityError` (no
`tools` capability), `MCPServerAlreadyRegisteredError` /
`MCPServerNotFoundError` (registry bookkeeping).

None of these are `ToolError` subclasses, and that's intentional:
`MCPToolAdapter.run()` doesn't catch or translate them at all — it just lets
`call_tool()` raise or return. `ToolExecutor` already wraps *any* exception
a tool raises into `ToolExecutionFailedError`, and already enforces its own
timeout via `asyncio.wait_for` around `tool.run()` regardless of what's
inside it. So an MCP tool failing shows up as a normal, structured
`ToolExecutionResult(success=False, error=ToolErrorInfo(code="execution_failed", ...))`
— the same shape a failing local tool produces. No MCP-aware branch exists
in `ToolExecutor` to maintain.

## Extension points

- **New transports**: implement `MCPTransport` (see above).
- **New capabilities**: this phase only wires up `tools`. A future phase
  adding `resources` or `prompts` support would extend `MCPSession` with
  `list_resources()`/`read_resource()` etc., and `MCPClient` would expose
  them — `ToolRegistry`/`ToolExecutor` are unaffected either way, since
  resources/prompts aren't `Tool`s.
- **Settings-driven server list**: today, servers are added by calling
  `mcp_registry.add_server(...)` in code. A natural next step is a
  `Settings.mcp_servers` field (however that ends up shaped) that a startup
  hook iterates over to call `add_server` automatically — deliberately not
  built yet, since there's no real server config to drive it with.
- **Tool name collisions across servers**: handled today by the
  `"{server_name}.{tool_name}"` qualification. If ergonomic short aliases
  are wanted later (e.g. `"create_issue"` when unambiguous), `ToolRegistry`
  already supports aliases (`register(tool, aliases=[...])`) — `MCPRegistry`
  would just need to pass one when there's no conflict.
