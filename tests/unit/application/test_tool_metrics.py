from nexus.application.tools.metrics import ToolMetricsCollector


def test_snapshot_of_unknown_tool_is_all_zero() -> None:
    collector = ToolMetricsCollector()

    snapshot = collector.snapshot("never-called")

    assert snapshot.execution_count == 0
    assert snapshot.success_count == 0
    assert snapshot.failure_count == 0
    assert snapshot.average_latency_ms == 0.0


def test_records_counts_and_average_latency() -> None:
    collector = ToolMetricsCollector()

    collector.record("calculator", success=True, latency_ms=10.0)
    collector.record("calculator", success=True, latency_ms=20.0)
    collector.record("calculator", success=False, latency_ms=30.0)

    snapshot = collector.snapshot("calculator")

    assert snapshot.execution_count == 3
    assert snapshot.success_count == 2
    assert snapshot.failure_count == 1
    assert snapshot.average_latency_ms == 20.0


def test_tool_names_lists_every_tool_with_at_least_one_record() -> None:
    collector = ToolMetricsCollector()
    collector.record("calculator", success=True, latency_ms=1.0)
    collector.record("clock", success=True, latency_ms=1.0)

    assert set(collector.tool_names()) == {"calculator", "clock"}
