import asyncio
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, HTTPException, UploadFile

from nexus.application.jobs.handlers import DOCUMENT_INGESTION_JOB_TYPE
from nexus.core.entities.job import Job
from nexus.interfaces.api.v1.deps import (
    DocumentIngestionServiceDep,
    DocumentLoadersDep,
    JobSchedulerDep,
    SettingsDep,
)
from nexus.interfaces.api.v1.schemas.documents import (
    DeleteDocumentResponse,
    DocumentSummaryOut,
    ReindexRequest,
    ReindexResponse,
    UploadResponse,
)

router = APIRouter(tags=["documents"])


@router.get("/documents", response_model=list[DocumentSummaryOut])
async def list_documents(service: DocumentIngestionServiceDep) -> list[DocumentSummaryOut]:
    summaries = await service.list_documents()
    return [DocumentSummaryOut(**vars(s)) for s in summaries]


@router.post("/documents", response_model=UploadResponse, status_code=202)
async def upload_document(
    file: UploadFile,
    settings: SettingsDep,
    loaders: DocumentLoadersDep,
    scheduler: JobSchedulerDep,
) -> UploadResponse:
    """Saves the upload, then hands ingestion to the background job system
    (Phase 8) — enqueues, doesn't ingest inline, since ingestion (loading,
    chunking, embedding) can take longer than an HTTP request should block.
    Poll `GET /jobs/{job_id}` for status.
    """
    extension = Path(file.filename or "").suffix.lower()
    if extension not in loaders:
        supported = sorted(loaders.keys())
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type {extension!r}. Supported: {supported}",
        )

    upload_dir = Path(settings.document_upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename or "upload").name
    destination = upload_dir / f"{uuid4()}_{safe_name}"

    content = await file.read()
    await asyncio.to_thread(destination.write_bytes, content)

    job = Job(id=uuid4(), type=DOCUMENT_INGESTION_JOB_TYPE, payload={"path": str(destination)})
    await scheduler.run_now(job)

    return UploadResponse(job_id=job.id, path=str(destination))


@router.post("/documents/reindex", response_model=ReindexResponse, status_code=202)
async def reindex_document(
    request: ReindexRequest, scheduler: JobSchedulerDep
) -> ReindexResponse:
    path = Path(request.source)
    if not path.is_file():
        raise HTTPException(status_code=404, detail=f"File not found: {request.source}")

    job = Job(
        id=uuid4(),
        type=DOCUMENT_INGESTION_JOB_TYPE,
        payload={"path": str(path), "force": True},
    )
    await scheduler.run_now(job)
    return ReindexResponse(job_id=job.id)


@router.delete("/documents/{source:path}", response_model=DeleteDocumentResponse)
async def delete_document(
    source: str, service: DocumentIngestionServiceDep
) -> DeleteDocumentResponse:
    deleted = await service.delete_document(source)
    return DeleteDocumentResponse(deleted_chunks=deleted)
