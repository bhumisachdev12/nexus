from pathlib import Path

import pytest

from nexus.infrastructure.tools.filesystem_tool import FilesystemReadTool


@pytest.fixture
def tool(tmp_path: Path) -> FilesystemReadTool:
    (tmp_path / "notes.txt").write_text("hello from disk")
    (tmp_path / "subdir").mkdir()
    (tmp_path / "subdir" / "nested.txt").write_text("nested content")
    return FilesystemReadTool(root_dir=str(tmp_path))


@pytest.mark.asyncio
async def test_reads_a_file_within_the_root(tool: FilesystemReadTool) -> None:
    result = await tool.run({"path": "notes.txt"})

    assert result == {"content": "hello from disk", "truncated": False}


@pytest.mark.asyncio
async def test_reads_a_nested_file_within_the_root(tool: FilesystemReadTool) -> None:
    result = await tool.run({"path": "subdir/nested.txt"})

    assert result["content"] == "nested content"


@pytest.mark.asyncio
async def test_rejects_path_traversal_outside_root(tool: FilesystemReadTool) -> None:
    with pytest.raises(ValueError, match="escapes"):
        await tool.run({"path": "../../etc/passwd"})


@pytest.mark.asyncio
async def test_raises_when_file_does_not_exist(tool: FilesystemReadTool) -> None:
    with pytest.raises(FileNotFoundError):
        await tool.run({"path": "missing.txt"})


@pytest.mark.asyncio
async def test_raises_when_path_is_a_directory(tool: FilesystemReadTool) -> None:
    with pytest.raises(FileNotFoundError):
        await tool.run({"path": "subdir"})


@pytest.mark.asyncio
async def test_truncates_content_beyond_max_bytes(tmp_path: Path) -> None:
    (tmp_path / "big.txt").write_text("x" * 100)
    tool = FilesystemReadTool(root_dir=str(tmp_path), max_bytes=10)

    result = await tool.run({"path": "big.txt"})

    assert len(result["content"]) == 10
    assert result["truncated"] is True


@pytest.mark.asyncio
async def test_creates_root_directory_if_missing(tmp_path: Path) -> None:
    root = tmp_path / "does-not-exist-yet"

    FilesystemReadTool(root_dir=str(root))

    assert root.is_dir()
