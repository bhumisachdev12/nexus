from uuid import uuid4

from fastapi import APIRouter

from nexus.agents.orchestration_job import ORCHESTRATION_JOB_TYPE
from nexus.core.entities.job import Job
from nexus.interfaces.api.v1.deps import JobSchedulerDep
from nexus.interfaces.api.v1.schemas.agents import RunAgentRequest, RunAgentResponse

router = APIRouter(tags=["agents"])


@router.post("/agents/run", response_model=RunAgentResponse, status_code=202)
async def run_agent(request: RunAgentRequest, scheduler: JobSchedulerDep) -> RunAgentResponse:
    """Runs the Planner/Orchestrator (Phase 7) as a background job (Phase 8) —
    orchestration can take as long as its longest agent loop, well past what
    an HTTP request should hold open. Poll `GET /jobs/{job_id}` for the
    plan's tasks, timeline, and final answer as they become available.
    """
    job = Job(
        id=uuid4(),
        type=ORCHESTRATION_JOB_TYPE,
        payload={"objective": request.objective},
    )
    await scheduler.run_now(job)
    return RunAgentResponse(job_id=job.id)
