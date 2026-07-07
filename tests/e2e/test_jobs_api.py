from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from nexus.core.entities.job import Job, JobStatus
from nexus.interfaces.api.v1 import deps
from nexus.main import app
from tests.fakes.job_repository import FakeJobRepository


@pytest.fixture
def repo():
    fake = FakeJobRepository()
    app.dependency_overrides[deps.get_job_repository] = lambda: fake
    yield fake
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_jobs_returns_seeded_jobs(repo) -> None:
    await repo.create(Job(id=uuid4(), type="document_ingestion"))
    await repo.create(Job(id=uuid4(), type="orchestration", status=JobStatus.COMPLETED))

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/jobs")

    assert response.status_code == 200
    assert len(response.json()) == 2


@pytest.mark.asyncio
async def test_list_jobs_filters_by_status(repo) -> None:
    await repo.create(Job(id=uuid4(), type="document_ingestion", status=JobStatus.FAILED))
    await repo.create(Job(id=uuid4(), type="orchestration", status=JobStatus.COMPLETED))

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/jobs", params={"status": "failed"})

    body = response.json()
    assert len(body) == 1
    assert body[0]["status"] == "failed"


@pytest.mark.asyncio
async def test_get_job_returns_full_detail(repo) -> None:
    job = Job(
        id=uuid4(),
        type="document_ingestion",
        status=JobStatus.COMPLETED,
        result={"chunks_stored": 3},
    )
    await repo.create(job)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(f"/api/v1/jobs/{job.id}")

    assert response.status_code == 200
    assert response.json()["result"] == {"chunks_stored": 3}


@pytest.mark.asyncio
async def test_get_job_404_for_unknown_id(repo) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(f"/api/v1/jobs/{uuid4()}")

    assert response.status_code == 404
