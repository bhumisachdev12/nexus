from pathlib import Path
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient

from nexus.application.documents.chunking import build_chunking_strategy
from nexus.application.documents.ingestion_service import DocumentIngestionService
from nexus.application.jobs.scheduler import JobScheduler
from nexus.application.memory.memory_manager import MemoryManager
from nexus.config.settings import Settings
from nexus.infrastructure.document_loaders.factory import build_document_loaders
from nexus.infrastructure.jobs.queue import InMemoryJobQueue
from nexus.interfaces.api.v1 import deps
from nexus.main import app
from tests.fakes.embedding_provider import FakeEmbeddingProvider
from tests.fakes.job_repository import FakeJobRepository
from tests.fakes.vector_store import FakeVectorStore
from tests.fakes.working_memory_store import FakeWorkingMemoryStore


@pytest.fixture
def stack(tmp_path):
    vector_store = FakeVectorStore()
    memory_manager = MemoryManager(vector_store, FakeEmbeddingProvider(), FakeWorkingMemoryStore())
    loaders = build_document_loaders()
    service = DocumentIngestionService(
        loaders, build_chunking_strategy("paragraph"), memory_manager, vector_store
    )
    job_repo = FakeJobRepository()
    scheduler = JobScheduler(InMemoryJobQueue(), job_repo)
    settings = Settings(document_upload_dir=str(tmp_path / "uploads"))

    app.dependency_overrides[deps.get_document_ingestion_service] = lambda: service
    app.dependency_overrides[deps.get_document_loaders] = lambda: loaders
    app.dependency_overrides[deps.get_job_scheduler] = lambda: scheduler
    app.dependency_overrides[deps.get_settings_dep] = lambda: settings

    yield service, job_repo, settings

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_upload_document_saves_file_and_enqueues_ingestion_job(stack) -> None:
    _service, job_repo, settings = stack

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/documents",
            files={"file": ("handbook.txt", b"All employees get unlimited PTO.", "text/plain")},
        )

    assert response.status_code == 202
    body = response.json()
    job = job_repo.jobs[UUID(body["job_id"])]
    assert job.type == "document_ingestion"
    assert job.payload["path"] == body["path"]
    assert Path(body["path"]).is_file()
    assert Path(body["path"]).parent == Path(settings.document_upload_dir)


@pytest.mark.asyncio
async def test_upload_rejects_unsupported_file_type(stack) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/documents",
            files={"file": ("virus.exe", b"binary", "application/octet-stream")},
        )

    assert response.status_code == 400


@pytest.mark.asyncio
async def test_list_documents_reflects_ingested_files(stack, tmp_path) -> None:
    service, _job_repo, _settings = stack
    doc_path = tmp_path / "handbook.md"
    doc_path.write_text("# Handbook\n\nUnlimited PTO for everyone.\n")
    await service.ingest(doc_path)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/documents")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["source"] == str(doc_path)
    assert body[0]["indexed_chunks"] > 0


@pytest.mark.asyncio
async def test_delete_document_removes_its_chunks(stack, tmp_path) -> None:
    service, _job_repo, _settings = stack
    doc_path = tmp_path / "handbook.md"
    doc_path.write_text("# Handbook\n\nUnlimited PTO for everyone.\n")
    await service.ingest(doc_path)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        delete_response = await client.delete(f"/api/v1/documents/{doc_path}")
        list_response = await client.get("/api/v1/documents")

    assert delete_response.status_code == 200
    assert delete_response.json()["deleted_chunks"] > 0
    assert list_response.json() == []


@pytest.mark.asyncio
async def test_reindex_document_enqueues_a_forced_ingestion_job(stack, tmp_path) -> None:
    _service, job_repo, _settings = stack
    doc_path = tmp_path / "handbook.md"
    doc_path.write_text("# Handbook\n\nUnlimited PTO for everyone.\n")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/documents/reindex", json={"source": str(doc_path)}
        )

    assert response.status_code == 202
    job = job_repo.jobs[UUID(response.json()["job_id"])]
    assert job.payload == {"path": str(doc_path), "force": True}


@pytest.mark.asyncio
async def test_reindex_missing_file_404s(stack, tmp_path) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/documents/reindex", json={"source": str(tmp_path / "missing.md")}
        )

    assert response.status_code == 404
