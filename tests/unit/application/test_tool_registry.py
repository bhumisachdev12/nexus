import pytest

from nexus.application.tools.tool_registry import ToolRegistry
from nexus.core.exceptions import ToolAlreadyRegisteredError, ToolDisabledError, ToolNotFoundError
from tests.fakes.tool import FakeTool, make_spec


def test_register_and_get_by_name() -> None:
    registry = ToolRegistry()
    tool = FakeTool(make_spec(name="calculator"))

    registry.register(tool)

    assert registry.get("calculator") is tool


def test_register_duplicate_name_raises() -> None:
    registry = ToolRegistry()
    registry.register(FakeTool(make_spec(name="calculator")))

    with pytest.raises(ToolAlreadyRegisteredError):
        registry.register(FakeTool(make_spec(name="calculator")))


def test_register_replace_true_overwrites() -> None:
    registry = ToolRegistry()
    registry.register(FakeTool(make_spec(name="calculator", version="1.0.0")))
    new_tool = FakeTool(make_spec(name="calculator", version="2.0.0"))

    registry.register(new_tool, replace=True)

    assert registry.get("calculator").spec.version == "2.0.0"


def test_get_unknown_tool_raises_not_found() -> None:
    registry = ToolRegistry()

    with pytest.raises(ToolNotFoundError):
        registry.get("nonexistent")


def test_lookup_by_alias() -> None:
    registry = ToolRegistry()
    tool = FakeTool(make_spec(name="calculator"))

    registry.register(tool, aliases=["calc", "math"])

    assert registry.get("calc") is tool
    assert registry.get("math") is tool


def test_disable_then_get_raises_disabled() -> None:
    registry = ToolRegistry()
    registry.register(FakeTool(make_spec(name="calculator")))

    registry.disable("calculator")

    with pytest.raises(ToolDisabledError):
        registry.get("calculator")


def test_enable_re_enables_a_disabled_tool() -> None:
    registry = ToolRegistry()
    registry.register(FakeTool(make_spec(name="calculator")))
    registry.disable("calculator")

    registry.enable("calculator")

    assert registry.is_enabled("calculator") is True
    registry.get("calculator")  # should not raise


def test_list_tools_filters_by_category() -> None:
    registry = ToolRegistry()
    registry.register(FakeTool(make_spec(name="calculator", category="computation")))
    registry.register(FakeTool(make_spec(name="clock", category="datetime")))

    results = registry.list_tools(category="computation")

    assert [spec.name for spec in results] == ["calculator"]


def test_list_tools_excludes_disabled_by_default() -> None:
    registry = ToolRegistry()
    registry.register(FakeTool(make_spec(name="calculator")))
    registry.disable("calculator")

    assert registry.list_tools() == []
    assert len(registry.list_tools(enabled_only=False)) == 1


def test_list_categories_is_sorted_and_deduplicated() -> None:
    registry = ToolRegistry()
    registry.register(FakeTool(make_spec(name="a", category="z_cat")))
    registry.register(FakeTool(make_spec(name="b", category="a_cat")))
    registry.register(FakeTool(make_spec(name="c", category="z_cat")))

    assert registry.list_categories() == ["a_cat", "z_cat"]


def test_find_searches_name_and_description() -> None:
    registry = ToolRegistry()
    registry.register(
        FakeTool(make_spec(name="calculator", description="Evaluate arithmetic expressions"))
    )
    registry.register(FakeTool(make_spec(name="clock", description="Tell the current time")))

    assert [s.name for s in registry.find("arithmetic")] == ["calculator"]
    assert [s.name for s in registry.find("clock")] == ["clock"]
    assert registry.find("nonexistent") == []


def test_unregister_removes_the_tool_entirely() -> None:
    registry = ToolRegistry()
    registry.register(FakeTool(make_spec(name="calculator")))

    registry.unregister("calculator")

    with pytest.raises(ToolNotFoundError):
        registry.get("calculator")


def test_unregister_also_removes_its_aliases() -> None:
    registry = ToolRegistry()
    registry.register(FakeTool(make_spec(name="calculator")), aliases=["calc"])

    registry.unregister("calculator")

    with pytest.raises(ToolNotFoundError):
        registry.get("calc")


def test_unregister_by_alias_removes_the_canonical_tool() -> None:
    registry = ToolRegistry()
    registry.register(FakeTool(make_spec(name="calculator")), aliases=["calc"])

    registry.unregister("calc")

    with pytest.raises(ToolNotFoundError):
        registry.get("calculator")


def test_unregister_unknown_tool_raises_not_found() -> None:
    registry = ToolRegistry()

    with pytest.raises(ToolNotFoundError):
        registry.unregister("nonexistent")
