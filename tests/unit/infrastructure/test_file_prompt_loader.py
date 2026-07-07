from pathlib import Path

import pytest

from nexus.core.exceptions import PromptNotFoundError
from nexus.infrastructure.prompts.file_prompt_loader import FilePromptLoader


def test_loads_an_existing_prompt(tmp_path: Path) -> None:
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents" / "react_system.md").write_text("hello prompt")
    loader = FilePromptLoader(str(tmp_path))

    assert loader.load("agents/react_system.md") == "hello prompt"


def test_raises_when_prompt_missing(tmp_path: Path) -> None:
    loader = FilePromptLoader(str(tmp_path))

    with pytest.raises(PromptNotFoundError):
        loader.load("agents/missing.md")


def test_loads_the_real_react_system_prompt_shipped_with_the_repo() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    loader = FilePromptLoader(str(repo_root / "prompts"))

    content = loader.load("agents/react_system.md")

    assert "$$TASK$$" in content
    assert "$$TOOLS$$" in content
