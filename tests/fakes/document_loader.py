from pathlib import Path

from nexus.core.entities.document import LoadedDocument


class FakeDocumentLoader:
    """DocumentLoader test double returning a pre-built LoadedDocument regardless of path."""

    supported_extensions = frozenset({".fake"})

    def __init__(self, document: LoadedDocument) -> None:
        self._document = document

    async def load(self, path: Path) -> LoadedDocument:
        return self._document
