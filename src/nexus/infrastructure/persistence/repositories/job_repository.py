from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from nexus.core.entities.job import Job, JobStatus
from nexus.core.exceptions import JobNotFoundError
from nexus.infrastructure.persistence.mappers import job_to_entity, job_to_model
from nexus.infrastructure.persistence.models import JobModel


class SQLAlchemyJobRepository:
    """JobRepository implementation backed by SQLAlchemy — session-per-call.

    Unlike `SQLAlchemyConversationRepository` (bound to one session per
    HTTP request, managed by `interfaces/api/v1/deps.py`), this is driven
    by a long-lived background worker pool with no natural request
    boundary — a job's lifecycle can span retry backoff sleeps, so holding
    one session open across it would be the wrong shape. Each method
    opens, uses, and closes its own session instead.
    """

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def create(self, job: Job) -> None:
        async with self._session_factory() as session:
            session.add(job_to_model(job))
            await session.commit()

    async def get(self, job_id: UUID) -> Job | None:
        async with self._session_factory() as session:
            model = await session.get(JobModel, str(job_id))
            return job_to_entity(model) if model else None

    async def update(self, job: Job) -> None:
        async with self._session_factory() as session:
            model = await session.get(JobModel, str(job.id))
            if model is None:
                raise JobNotFoundError(job.id)
            _copy_onto(model, job)
            await session.commit()

    async def list(
        self,
        *,
        status: JobStatus | None = None,
        job_type: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Job]:
        stmt = select(JobModel).order_by(JobModel.created_at.desc())
        if status is not None:
            stmt = stmt.where(JobModel.status == status.value)
        if job_type is not None:
            stmt = stmt.where(JobModel.type == job_type)
        stmt = stmt.offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)

        async with self._session_factory() as session:
            result = await session.execute(stmt)
            return [job_to_entity(model) for model in result.scalars().all()]

    async def delete(self, job_id: UUID) -> None:
        async with self._session_factory() as session:
            model = await session.get(JobModel, str(job_id))
            if model is None:
                raise JobNotFoundError(job_id)
            await session.delete(model)
            await session.commit()


def _copy_onto(model: JobModel, job: Job) -> None:
    fresh = job_to_model(job)
    for column in JobModel.__table__.columns.keys():
        if column != "id":
            setattr(model, column, getattr(fresh, column))
