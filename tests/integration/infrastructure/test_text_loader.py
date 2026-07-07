from pathlib import Path

import pytest

from nexus.infrastructure.document_loaders.text_loader import PlainTextLoader


@pytest.mark.asyncio
async def test_loads_plain_text_as_a_single_page_single_block(tmp_path: Path) -> None:
    path = tmp_path / "notes.txt"
    path.write_text("Hello plain text world.")

    document = await PlainTextLoader().load(path)

    assert document.title == "notes"
    assert document.has_pagination is False
    assert len(document.pages) == 1
    assert len(document.pages[0]) == 1
    assert document.pages[0][0].text == "Hello plain text world."
    assert document.pages[0][0].section is None


@pytest.mark.asyncio
async def test_supported_extensions_contains_txt() -> None:
    assert ".txt" in PlainTextLoader.supported_extensions
