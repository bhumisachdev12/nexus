import asyncio
from pathlib import Path

from docx import Document as DocxDocument

from nexus.core.entities.document import LoadedDocument, TextBlock


class DocxLoader:
    """Loads .docx, tracking paragraphs styled "Heading N"/"Title" as section boundaries.

    DOCX exposes paragraph styles directly, which is a more reliable
    section signal than anything available for PDF/plain text.
    """

    supported_extensions = frozenset({".docx"})

    async def load(self, path: Path) -> LoadedDocument:
        return await asyncio.to_thread(self._load_sync, path)

    def _load_sync(self, path: Path) -> LoadedDocument:
        document = DocxDocument(str(path))
        title = document.core_properties.title or path.stem

        blocks: list[TextBlock] = []
        current_section: str | None = None
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue
            style_name = (paragraph.style.name or "") if paragraph.style else ""
            if _is_heading_style(style_name):
                current_section = text
            blocks.append(TextBlock(text=text, section=current_section))

        return LoadedDocument(title=title, pages=[blocks], has_pagination=False)


def _is_heading_style(style_name: str) -> bool:
    lowered = style_name.lower()
    return lowered.startswith("heading") or lowered == "title"
