from uuid import UUID

from pydantic import BaseModel


class DocumentSummaryOut(BaseModel):
    source: str
    title: str | None
    indexed_chunks: int
    file_hash: str


class UploadResponse(BaseModel):
    job_id: UUID
    path: str


class ReindexRequest(BaseModel):
    source: str


class ReindexResponse(BaseModel):
    job_id: UUID


class DeleteDocumentResponse(BaseModel):
    deleted_chunks: int
