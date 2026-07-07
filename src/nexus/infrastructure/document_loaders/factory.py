from nexus.core.ports.document_loader import DocumentLoader
from nexus.infrastructure.document_loaders.docx_loader import DocxLoader
from nexus.infrastructure.document_loaders.html_loader import HtmlLoader
from nexus.infrastructure.document_loaders.markdown_loader import MarkdownLoader
from nexus.infrastructure.document_loaders.pdf_loader import PdfLoader
from nexus.infrastructure.document_loaders.text_loader import PlainTextLoader


def build_document_loaders() -> dict[str, DocumentLoader]:
    """Map file extension -> loader, for `DocumentIngestionService` to dispatch on.

    Adding a new format means writing one loader implementing
    `DocumentLoader` and adding it to this list — nothing else changes.
    """
    loaders: list[DocumentLoader] = [
        PlainTextLoader(),
        MarkdownLoader(),
        HtmlLoader(),
        PdfLoader(),
        DocxLoader(),
    ]
    return {ext: loader for loader in loaders for ext in loader.supported_extensions}
