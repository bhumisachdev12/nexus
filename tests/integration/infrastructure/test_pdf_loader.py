from pathlib import Path

import pytest
from reportlab.pdfgen import canvas

from nexus.infrastructure.document_loaders.pdf_loader import PdfLoader


def _make_pdf(path: Path, pages_text: list[str]) -> None:
    c = canvas.Canvas(str(path))
    for text in pages_text:
        c.drawString(100, 750, text)
        c.showPage()
    c.save()


@pytest.mark.asyncio
async def test_loads_one_block_per_real_page(tmp_path: Path) -> None:
    path = tmp_path / "doc.pdf"
    _make_pdf(path, ["Hello from page one.", "Hello from page two."])

    document = await PdfLoader().load(path)

    assert document.has_pagination is True
    assert len(document.pages) == 2
    assert "Hello from page one." in document.pages[0][0].text
    assert "Hello from page two." in document.pages[1][0].text


@pytest.mark.asyncio
async def test_pdf_chunks_have_no_section_metadata(tmp_path: Path) -> None:
    path = tmp_path / "doc.pdf"
    _make_pdf(path, ["Just one page."])

    document = await PdfLoader().load(path)

    assert document.pages[0][0].section is None


@pytest.mark.asyncio
async def test_falls_back_to_filename_stem_when_no_title_metadata(tmp_path: Path) -> None:
    path = tmp_path / "my_report.pdf"
    c = canvas.Canvas(str(path))
    c.setTitle("")  # reportlab sets its own default ("untitled") unless cleared
    c.drawString(100, 750, "Some content.")
    c.showPage()
    c.save()

    document = await PdfLoader().load(path)

    assert document.title == "my_report"
