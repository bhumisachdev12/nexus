from pathlib import Path

import pytest
from docx import Document as DocxDocument

from nexus.infrastructure.document_loaders.docx_loader import DocxLoader


def _make_docx(path: Path) -> None:
    document = DocxDocument()
    document.add_heading("My Title", level=1)
    document.add_paragraph("First paragraph text.")
    document.add_heading("Section Two", level=2)
    document.add_paragraph("Second paragraph text.")
    document.save(str(path))


@pytest.mark.asyncio
async def test_loads_as_a_single_non_paginated_page(tmp_path: Path) -> None:
    path = tmp_path / "doc.docx"
    _make_docx(path)

    document = await DocxLoader().load(path)

    assert document.has_pagination is False
    assert len(document.pages) == 1


@pytest.mark.asyncio
async def test_tracks_sections_from_heading_styles(tmp_path: Path) -> None:
    path = tmp_path / "doc.docx"
    _make_docx(path)

    document = await DocxLoader().load(path)
    blocks = document.pages[0]

    first_para = next(b for b in blocks if b.text == "First paragraph text.")
    second_para = next(b for b in blocks if b.text == "Second paragraph text.")
    assert first_para.section == "My Title"
    assert second_para.section == "Section Two"


@pytest.mark.asyncio
async def test_falls_back_to_filename_stem_when_no_core_title(tmp_path: Path) -> None:
    path = tmp_path / "untitled_report.docx"
    _make_docx(path)

    document = await DocxLoader().load(path)

    assert document.title == "untitled_report"


@pytest.mark.asyncio
async def test_uses_core_properties_title_when_present(tmp_path: Path) -> None:
    path = tmp_path / "doc.docx"
    document = DocxDocument()
    document.core_properties.title = "Explicit Core Title"
    document.add_paragraph("Some text.")
    document.save(str(path))

    loaded = await DocxLoader().load(path)

    assert loaded.title == "Explicit Core Title"
