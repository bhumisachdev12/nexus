import asyncio
from pathlib import Path

from pypdf import PdfReader

from nexus.core.entities.document import LoadedDocument, TextBlock


class PdfLoader:
    """Loads .pdf with real page boundaries — one page per `LoadedDocument.pages` entry.

    No section detection: PDF text extraction gives no reliable heading
    structure without layout analysis, which is out of scope here.
    """

    supported_extensions = frozenset({".pdf"})

    async def load(self, path: Path) -> LoadedDocument:
        return await asyncio.to_thread(self._load_sync, path)

    def _load_sync(self, path: Path) -> LoadedDocument:
        reader = PdfReader(str(path))
        title = (reader.metadata.title if reader.metadata else None) or path.stem
        pages = [[TextBlock(text=page.extract_text() or "")] for page in reader.pages]
        return LoadedDocument(title=title, pages=pages, has_pagination=True)
