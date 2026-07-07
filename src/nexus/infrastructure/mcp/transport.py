import asyncio
import json
from typing import Any, Protocol

from nexus.infrastructure.mcp.models import MCPConnectionError, MCPProtocolError, MCPTimeoutError


class MCPTransport(Protocol):
    """The wire mechanism an `MCPSession` speaks JSON-RPC over.

    `MCPClient`/`MCPSession` depend only on this Protocol — never on
    `StdioTransport` or any other concrete transport — which is what "do
    not hardcode transport logic into the client" means in practice.
    Adding HTTP or WebSocket support later is a new class satisfying this
    same shape, not a change to session.py/client.py (see docs/mcp.md).
    """

    async def connect(self) -> None: ...

    async def send_request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        """Send one JSON-RPC request and return its `result` (raises on error)."""
        ...

    async def close(self) -> None: ...

    @property
    def is_connected(self) -> bool: ...


class StdioTransport:
    """MCPTransport over a child process's stdin/stdout.

    Messages are newline-delimited JSON-RPC 2.0 objects, per the MCP stdio
    transport spec — each message is exactly one line, so framing is just
    "write a line" / "read a line," no length-prefixing needed.
    """

    def __init__(
        self, command: list[str], env: dict[str, str] | None = None, timeout_seconds: float = 30.0
    ) -> None:
        self._command = command
        self._env = env
        self._timeout_seconds = timeout_seconds
        self._process: asyncio.subprocess.Process | None = None
        self._next_id = 0
        self._lock = asyncio.Lock()

    @property
    def is_connected(self) -> bool:
        return self._process is not None and self._process.returncode is None

    async def connect(self) -> None:
        self._process = await asyncio.create_subprocess_exec(
            *self._command,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=self._env,
        )

    async def send_request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        if not self.is_connected:
            raise MCPConnectionError("Transport is not connected")

        async with self._lock:
            self._next_id += 1
            request_id = self._next_id
            request = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
            try:
                return await asyncio.wait_for(
                    self._write_and_read(request), timeout=self._timeout_seconds
                )
            except TimeoutError as exc:
                message = f"'{method}' timed out after {self._timeout_seconds}s"
                raise MCPTimeoutError(message) from exc

    async def _write_and_read(self, request: dict[str, Any]) -> dict[str, Any]:
        assert self._process is not None and self._process.stdin and self._process.stdout
        line = json.dumps(request) + "\n"
        self._process.stdin.write(line.encode())
        await self._process.stdin.drain()

        response_line = await self._process.stdout.readline()
        if not response_line:
            raise MCPConnectionError("Server closed the connection unexpectedly")

        try:
            response = json.loads(response_line)
        except json.JSONDecodeError as exc:
            raise MCPProtocolError(f"Non-JSON response: {response_line!r}") from exc

        error = response.get("error")
        if error is not None:
            raise MCPProtocolError(error.get("message", "Unknown MCP error"))

        return response.get("result", {})

    async def close(self) -> None:
        if self._process is None:
            return
        if self._process.stdin is not None:
            self._process.stdin.close()
        try:
            await asyncio.wait_for(self._process.wait(), timeout=5.0)
        except TimeoutError:
            self._process.kill()
        self._process = None
