"""A tiny stdlib-only fake MCP server, for tests only.

Reads newline-delimited JSON-RPC 2.0 requests from stdin and writes
newline-delimited JSON-RPC responses to stdout. This is NOT a real MCP
server (no GitHub/filesystem/browser/etc. capability) — it exists purely
so integration tests can drive the real `StdioTransport` end-to-end
without any network access or external process dependency.
"""

import json
import sys
from typing import Any


def _handle(request: dict[str, Any]) -> dict[str, Any]:
    method = request["method"]
    request_id = request.get("id")

    if method == "initialize":
        result = {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "fake-server", "version": "0.0.1"},
        }
    elif method == "tools/list":
        result = {"tools": [_ECHO_TOOL, _FAIL_TOOL]}
    elif method == "tools/call":
        result = _call_tool(request.get("params", {}))
    elif method == "ping":
        result = {}
    else:
        return _error(request_id, -32601, f"Method not found: {method}")

    return {"jsonrpc": "2.0", "id": request_id, "result": result}


_ECHO_TOOL = {
    "name": "echo",
    "description": "Echo back the given text",
    "inputSchema": {
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    },
}
_FAIL_TOOL = {
    "name": "fail",
    "description": "Always reports a tool-level failure",
    "inputSchema": {"type": "object", "properties": {}},
}


def _call_tool(params: dict[str, Any]) -> dict[str, Any]:
    name = params.get("name")
    arguments = params.get("arguments", {})
    if name == "echo":
        return {"content": [{"type": "text", "text": arguments.get("text", "")}], "isError": False}
    if name == "fail":
        return {"content": [{"type": "text", "text": "simulated failure"}], "isError": True}
    return {"content": [{"type": "text", "text": f"Unknown tool: {name}"}], "isError": True}


def _error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        request = json.loads(line)
        response = _handle(request)
        sys.stdout.write(json.dumps(response) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
