import asyncio
import time
from typing import Any
from uuid import uuid4

import jsonschema

from nexus.application.tools.metrics import ToolMetricsCollector
from nexus.application.tools.tool_registry import ToolRegistry
from nexus.core.entities.tool import ToolErrorInfo, ToolExecutionResult, ToolSpec
from nexus.core.exceptions import (
    ToolError,
    ToolExecutionFailedError,
    ToolPermissionDeniedError,
    ToolResultValidationError,
    ToolTimeoutError,
    ToolValidationError,
)
from nexus.core.ports.tool import Tool

_RETRYABLE_ERRORS = (ToolTimeoutError, ToolExecutionFailedError)


class ToolExecutor:
    """Runs tools through validation, permission checks, timeout, and retries.

    Never imports anything from `infrastructure/tools` — it only knows the
    `Tool` port and `ToolSpec`, so a future MCP-backed tool executes
    through exactly the same path as a local Python one. Always returns a
    `ToolExecutionResult`; it never lets a `ToolError` propagate to the caller.
    """

    def __init__(
        self,
        registry: ToolRegistry,
        metrics: ToolMetricsCollector | None = None,
        default_max_retries: int = 0,
        retry_backoff_seconds: float = 0.05,
    ) -> None:
        self._registry = registry
        self._metrics = metrics or ToolMetricsCollector()
        self._default_max_retries = default_max_retries
        self._retry_backoff_seconds = retry_backoff_seconds

    @property
    def metrics(self) -> ToolMetricsCollector:
        return self._metrics

    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        *,
        granted_permissions: frozenset[str] | None = None,
        max_retries: int | None = None,
    ) -> ToolExecutionResult:
        execution_id = uuid4()
        start = time.monotonic()

        try:
            tool = self._registry.get(tool_name)
            self._check_permissions(tool.spec, granted_permissions)
            self._validate_arguments(tool.spec, arguments)

            retries = self._default_max_retries if max_retries is None else max_retries
            output = await self._run_with_retries(tool, arguments, retries)

            self._validate_result(tool.spec, output)

            latency_ms = self._elapsed_ms(start)
            self._metrics.record(tool_name, success=True, latency_ms=latency_ms)
            return ToolExecutionResult(
                execution_id=execution_id,
                tool_name=tool_name,
                success=True,
                output=output,
                latency_ms=latency_ms,
            )
        except ToolError as exc:
            latency_ms = self._elapsed_ms(start)
            self._metrics.record(tool_name, success=False, latency_ms=latency_ms)
            return ToolExecutionResult(
                execution_id=execution_id,
                tool_name=tool_name,
                success=False,
                error=ToolErrorInfo(code=exc.code, message=str(exc)),
                latency_ms=latency_ms,
            )

    @staticmethod
    def _elapsed_ms(start: float) -> float:
        return (time.monotonic() - start) * 1000

    @staticmethod
    def _check_permissions(spec: ToolSpec, granted: frozenset[str] | None) -> None:
        if granted is None:
            return
        missing = spec.permissions - granted
        if missing:
            raise ToolPermissionDeniedError(spec.name, missing)

    @staticmethod
    def _validate_arguments(spec: ToolSpec, arguments: dict[str, Any]) -> None:
        try:
            jsonschema.validate(instance=arguments, schema=spec.parameters_schema)
        except jsonschema.ValidationError as exc:
            raise ToolValidationError(
                f"Invalid arguments for '{spec.name}': {exc.message}"
            ) from exc

    @staticmethod
    def _validate_result(spec: ToolSpec, output: Any) -> None:
        try:
            jsonschema.validate(instance=output, schema=spec.result_schema)
        except jsonschema.ValidationError as exc:
            raise ToolResultValidationError(
                f"Tool '{spec.name}' produced an invalid result: {exc.message}"
            ) from exc

    async def _run_with_retries(
        self, tool: Tool, arguments: dict[str, Any], max_retries: int
    ) -> Any:
        attempt = 0
        while True:
            try:
                return await self._run_once(tool, arguments)
            except _RETRYABLE_ERRORS:
                if attempt >= max_retries:
                    raise
                attempt += 1
                if self._retry_backoff_seconds:
                    await asyncio.sleep(self._retry_backoff_seconds)

    @staticmethod
    async def _run_once(tool: Tool, arguments: dict[str, Any]) -> Any:
        try:
            return await asyncio.wait_for(tool.run(arguments), timeout=tool.spec.timeout_seconds)
        except TimeoutError as exc:
            raise ToolTimeoutError(tool.spec.name, tool.spec.timeout_seconds) from exc
        except ToolError:
            raise
        except Exception as exc:
            raise ToolExecutionFailedError(f"Tool '{tool.spec.name}' failed: {exc}") from exc
