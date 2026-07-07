from typing import Any

from nexus.infrastructure.mcp.models import MCPConnectionError


class FakeTransport:
    """MCPTransport test double with scripted per-method responses."""

    def __init__(
        self,
        responses: dict[str, Any] | None = None,
        fail_connect: bool = False,
        disconnect_after_calls: int | None = None,
    ) -> None:
        self._responses = responses or {}
        self._fail_connect = fail_connect
        self._disconnect_after_calls = disconnect_after_calls
        self._connected = False
        self._call_count = 0
        self.requests: list[tuple[str, dict[str, Any]]] = []

    @property
    def is_connected(self) -> bool:
        return self._connected

    async def connect(self) -> None:
        if self._fail_connect:
            raise MCPConnectionError("simulated connect failure")
        self._connected = True

    async def send_request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        self.requests.append((method, params))
        self._call_count += 1

        if not self._connected:
            raise MCPConnectionError("not connected")
        if (
            self._disconnect_after_calls is not None
            and self._call_count > self._disconnect_after_calls
        ):
            self._connected = False
            raise MCPConnectionError("simulated disconnect")
        if method not in self._responses:
            raise MCPConnectionError(f"No scripted response for method: {method}")
        return self._responses[method]

    async def close(self) -> None:
        self._connected = False
