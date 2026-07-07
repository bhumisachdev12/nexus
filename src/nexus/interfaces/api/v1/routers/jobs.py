from uuid import UUID

from fastapi import APIRouter, HTTPException

from nexus.core.entities.job import JobStatus
from nexus.interfaces.api.v1.deps import JobRepositoryDep
from nexus.interfaces.api.v1.schemas.jobs import JobOut

router = APIRouter(tags=["jobs"])


@router.get("/jobs", response_model=list[JobOut])
async def list_jobs(
    repo: JobRepositoryDep,
    status: JobStatus | None = None,
    job_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[JobOut]:
    jobs = await repo.list(status=status, job_type=job_type, limit=limit, offset=offset)
    return [_to_out(j) for j in jobs]


@router.get("/jobs/{job_id}", response_model=JobOut)
async def get_job(job_id: UUID, repo: JobRepositoryDep) -> JobOut:
    job = await repo.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")
    return _to_out(job)


def _to_out(job) -> JobOut:
    return JobOut(
        id=job.id,
        type=job.type,
        status=job.status.value,
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        retry_count=job.retry_count,
        max_retries=job.max_retries,
        payload=job.payload,
        result=job.result,
        error=job.error,
    )
