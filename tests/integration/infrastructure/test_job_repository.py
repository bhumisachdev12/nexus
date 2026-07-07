from pathlib import Path
from uuid import uuid4

import pytest

from nexus.core.entities.job import Job, JobStatus
from nexus.core.exceptions import JobNotFoundError
from nexus.infrastructure.persistence.models import Base
from nexus.infrastructure.persistence.repositories.job_repository import SQLAlchemyJobRepository
from nexus.infrastructure.persistence.session import create_engine, create_session_factory


@pytest.fixture
async def repo(tmp_path: Path) -> SQLAlchemyJobRepository:
    engine = create_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = create_session_factory(engine)
    yield SQLAlchemyJobRepository(session_factory)

    await engine.dispose()


def _job(**overrides) -> Job:
    defaults = {"id": uuid4(), "type": "document_ingestion", "payload": {"path": "a.txt"}}
    defaults.update(overrides)
    return Job(**defaults)


@pytest.mark.asyncio
async def test_create_and_get_round_trips(repo: SQLAlchemyJobRepository) -> None:
    job = _job()

    await repo.create(job)
    fetched = await repo.get(job.id)

    assert fetched is not None
    assert fetched.id == job.id
    assert fetched.type == job.type
    assert fetched.payload == job.payload
    assert fetched.status == JobStatus.PENDING


@pytest.mark.asyncio
async def test_get_returns_none_when_missing(repo: SQLAlchemyJobRepository) -> None:
    assert await repo.get(uuid4()) is None


@pytest.mark.asyncio
async def test_update_persists_status_result_and_error(repo: SQLAlchemyJobRepository) -> None:
    job = _job()
    await repo.create(job)

    job.status = JobStatus.COMPLETED
    job.result = {"chunks_stored": 3}
    job.retry_count = 1
    await repo.update(job)

    fetched = await repo.get(job.id)
    assert fetched.status == JobStatus.COMPLETED
    assert fetched.result == {"chunks_stored": 3}
    assert fetched.retry_count == 1


@pytest.mark.asyncio
async def test_update_unknown_job_raises(repo: SQLAlchemyJobRepository) -> None:
    with pytest.raises(JobNotFoundError):
        await repo.update(_job())


@pytest.mark.asyncio
async def test_list_filters_by_status_and_type(repo: SQLAlchemyJobRepository) -> None:
    pending = _job(type="document_ingestion")
    completed = _job(type="orchestration", status=JobStatus.COMPLETED)
    await repo.create(pending)
    await repo.create(completed)

    only_completed = await repo.list(status=JobStatus.COMPLETED)
    assert [j.id for j in only_completed] == [completed.id]

    only_ingestion = await repo.list(job_type="document_ingestion")
    assert [j.id for j in only_ingestion] == [pending.id]


@pytest.mark.asyncio
async def test_list_respects_limit_and_offset(repo: SQLAlchemyJobRepository) -> None:
    for _ in range(3):
        await repo.create(_job())

    page = await repo.list(limit=1, offset=1)

    assert len(page) == 1


@pytest.mark.asyncio
async def test_delete_removes_the_job(repo: SQLAlchemyJobRepository) -> None:
    job = _job()
    await repo.create(job)

    await repo.delete(job.id)

    assert await repo.get(job.id) is None


@pytest.mark.asyncio
async def test_delete_unknown_job_raises(repo: SQLAlchemyJobRepository) -> None:
    with pytest.raises(JobNotFoundError):
        await repo.delete(uuid4())
