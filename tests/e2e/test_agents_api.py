from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient

from nexus.application.jobs.scheduler import JobScheduler
from nexus.infrastructure.jobs.queue import InMemoryJobQueue
from nexus.interfaces.api.v1 import deps
from nexus.main import app
from tests.fakes.job_repository import FakeJobRepository


@pytest.fixture
def scheduler():
    job_repo = FakeJobRepository()
    sched = JobScheduler(InMemoryJobQueue(), job_repo)
    app.dependency_overrides[deps.get_job_scheduler] = lambda: sched
    yield sched, job_repo
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_run_agent_enqueues_an_orchestration_job(scheduler) -> None:
    _sched, job_repo = scheduler

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/agents/run", json={"objective": "Compare vector databases"}
        )

    assert response.status_code == 202
    job_id = response.json()["job_id"]
    job = job_repo.jobs[UUID(job_id)]
    assert job.type == "orchestration"
    assert job.payload == {"objective": "Compare vector databases"}


@pytest.mark.asyncio
async def test_run_agent_rejects_empty_objective(scheduler) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/agents/run", json={"objective": ""})

    assert response.status_code == 422
