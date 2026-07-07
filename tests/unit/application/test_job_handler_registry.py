import pytest

from nexus.application.jobs.handler_registry import JobHandlerRegistry
from nexus.core.exceptions import JobHandlerNotFoundError


async def _handler(payload: dict) -> dict:
    return {"ok": True}


def test_register_and_get() -> None:
    registry = JobHandlerRegistry()
    registry.register("echo", _handler)

    assert registry.get("echo") is _handler


def test_get_unknown_type_raises() -> None:
    registry = JobHandlerRegistry()

    with pytest.raises(JobHandlerNotFoundError):
        registry.get("nonexistent")


def test_list_types() -> None:
    registry = JobHandlerRegistry()
    registry.register("a", _handler)
    registry.register("b", _handler)

    assert set(registry.list_types()) == {"a", "b"}
