from pathlib import Path

import pytest

from nexus.infrastructure.document_loaders.markdown_loader import MarkdownLoader


@pytest.mark.asyncio
async def test_extracts_title_from_first_heading(tmp_path: Path) -> None:
    path = tmp_path / "doc.md"
    path.write_text("# My Title\n\nSome intro text.\n")

    document = await MarkdownLoader().load(path)

    assert document.title == "My Title"
    assert document.has_pagination is False


@pytest.mark.asyncio
async def test_tracks_sections_from_headings(tmp_path: Path) -> None:
    path = tmp_path / "doc.md"
    path.write_text("# Title\n\nIntro paragraph.\n\n## Sub Section\n\nSub paragraph text.\n")

    document = await MarkdownLoader().load(path)
    blocks = document.pages[0]

    sections = {b.section for b in blocks}
    assert sections == {"Title", "Sub Section"}
    intro_block = next(b for b in blocks if b.text == "Intro paragraph.")
    assert intro_block.section == "Title"
    sub_block = next(b for b in blocks if b.text == "Sub paragraph text.")
    assert sub_block.section == "Sub Section"


@pytest.mark.asyncio
async def test_strips_inline_markdown_syntax(tmp_path: Path) -> None:
    path = tmp_path / "doc.md"
    path.write_text("Some **bold** and *italic* and `code` and [a link](http://example.com).\n")

    document = await MarkdownLoader().load(path)

    text = document.pages[0][0].text
    assert "**" not in text
    assert "`" not in text
    assert "[a link]" not in text
    assert "bold" in text
    assert "italic" in text
    assert "code" in text
    assert "a link" in text


@pytest.mark.asyncio
async def test_joins_multiline_paragraphs_into_one_block(tmp_path: Path) -> None:
    path = tmp_path / "doc.md"
    path.write_text("Line one of paragraph.\nLine two of paragraph.\n\nNext paragraph.\n")

    document = await MarkdownLoader().load(path)
    blocks = document.pages[0]

    assert len(blocks) == 2
    assert "Line one of paragraph. Line two of paragraph." == blocks[0].text


@pytest.mark.asyncio
async def test_falls_back_to_filename_stem_when_no_heading(tmp_path: Path) -> None:
    path = tmp_path / "untitled_notes.md"
    path.write_text("Just plain text, no heading.\n")

    document = await MarkdownLoader().load(path)

    assert document.title == "untitled_notes"
