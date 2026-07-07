from pathlib import Path
from typing import Protocol

from nexus.core.entities.document import LoadedDocument


class DocumentLoader(Protocol):
    """Extracts structured text from one document format.

    Deliberately format-specific parsing only — cleaning (whitespace/
    unicode hygiene) and chunking are uniform, format-agnostic stages that
    happen after loading (see `application/documents/`), so adding a new
    format means writing one loader, not touching the rest of the pipeline.
    """

    supported_extensions: frozenset[str]

    async def load(self, path: Path) -> LoadedDocument: ...
