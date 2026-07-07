from pathlib import Path

import pytest

from nexus.infrastructure.document_loaders.html_loader import HtmlLoader


@pytest.mark.asyncio
async def test_extracts_title_from_title_tag(tmp_path: Path) -> None:
    path = tmp_path / "page.html"
    path.write_text("<html><head><title>Page Title</title></head><body><p>Hi</p></body></html>")

    document = await HtmlLoader().load(path)

    assert document.title == "Page Title"
    assert document.has_pagination is False


@pytest.mark.asyncio
async def test_tracks_sections_from_headings(tmp_path: Path) -> None:
    path = tmp_path / "page.html"
    path.write_text(
        "<html><body>"
        "<h1>Intro</h1><p>Intro paragraph.</p>"
        "<h2>Details</h2><p>Details paragraph.</p>"
        "</body></html>"
    )

    document = await HtmlLoader().load(path)
    blocks = document.pages[0]

    intro = next(b for b in blocks if b.text == "Intro paragraph.")
    details = next(b for b in blocks if b.text == "Details paragraph.")
    assert intro.section == "Intro"
    assert details.section == "Details"


@pytest.mark.asyncio
async def test_strips_script_and_style_tags(tmp_path: Path) -> None:
    path = tmp_path / "page.html"
    path.write_text(
        "<html><body><style>p{color:red}</style><script>alert(1)</script>"
        "<p>Visible text</p></body></html>"
    )

    document = await HtmlLoader().load(path)
    texts = [b.text for b in document.pages[0]]

    assert texts == ["Visible text"]


@pytest.mark.asyncio
async def test_does_not_duplicate_nested_block_text(tmp_path: Path) -> None:
    path = tmp_path / "page.html"
    path.write_text("<html><body><div><p>Nested paragraph text.</p></div></body></html>")

    document = await HtmlLoader().load(path)
    texts = [b.text for b in document.pages[0]]

    assert texts == ["Nested paragraph text."]


@pytest.mark.asyncio
async def test_falls_back_to_filename_stem_when_no_title_tag(tmp_path: Path) -> None:
    path = tmp_path / "untitled.html"
    path.write_text("<html><body><p>No title here.</p></body></html>")

    document = await HtmlLoader().load(path)

    assert document.title == "untitled"
