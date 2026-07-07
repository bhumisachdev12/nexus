from collections import defaultdict
from dataclasses import dataclass


@dataclass
class ToolMetricsSnapshot:
    tool_name: str
    execution_count: int
    success_count: int
    failure_count: int
    average_latency_ms: float


class ToolMetricsCollector:
    """In-memory execution metrics, per tool, for the process's lifetime.

    Deliberately simple (no external metrics backend) — a real deployment
    would swap this for something exporting to Prometheus/OTel, but that's
    an infrastructure concern for a later phase, not something
    `ToolExecutor` needs to know about.
    """

    def __init__(self) -> None:
        self._records: dict[str, list[tuple[bool, float]]] = defaultdict(list)

    def record(self, tool_name: str, *, success: bool, latency_ms: float) -> None:
        self._records[tool_name].append((success, latency_ms))

    def snapshot(self, tool_name: str) -> ToolMetricsSnapshot:
        records = self._records.get(tool_name, [])
        count = len(records)
        successes = sum(1 for success, _ in records if success)
        total_latency = sum(latency for _, latency in records)
        return ToolMetricsSnapshot(
            tool_name=tool_name,
            execution_count=count,
            success_count=successes,
            failure_count=count - successes,
            average_latency_ms=(total_latency / count) if count else 0.0,
        )

    def tool_names(self) -> list[str]:
        return list(self._records.keys())
