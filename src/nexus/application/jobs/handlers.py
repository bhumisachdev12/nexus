from pathlib import Path
from typing import Any

from nexus.application.documents.ingestion_service import DocumentIngestionService
from nexus.application.jobs.handler_registry import JobHandler
from nexus.core.exceptions import JobValidationError

DOCUMENT_INGESTION_JOB_TYPE = "document_ingestion"


def make_document_ingestion_handler(service: DocumentIngestionService) -> JobHandler:
    """Thin adapter: payload in, `DocumentIngestionService.ingest()` result out.

    No ingestion logic lives here — this only translates a job payload
    into the call `DocumentIngestionService` already exposes (Phase 6).
    """

    async def handler(payload: dict[str, Any]) -> dict[str, Any]:
        path_str = payload.get("path")
        if not path_str:
            raise JobValidationError("document_ingestion job payload requires a 'path'")

        result = await service.ingest(
            Path(path_str), tags=payload.get("tags"), force=bool(payload.get("force", False))
        )
        return {
            "source": result.source,
            "is_duplicate": result.is_duplicate,
            "total_chunks": result.total_chunks,
            "chunks_stored": result.chunks_stored,
            "chunks_reused": result.chunks_reused,
            "chunks_removed": result.chunks_removed,
        }

    return handler
