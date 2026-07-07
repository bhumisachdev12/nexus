import asyncio
import json
from pathlib import Path
from uuid import uuid4

import pytest

from nexus.agents.factory import build_agent_registry
from nexus.agents.orchestration_job import ORCHESTRATION_JOB_TYPE, make_orchestration_handler
from nexus.agents.orchestrator import Orchestrator
from nexus.agents.planner import Planner
from nexus.application.documents.chunking import build_chunking_strategy
from nexus.application.documents.ingestion_service import DocumentIngestionService
from nexus.application.jobs.handler_registry import JobHandlerRegistry
from nexus.application.jobs.handlers import (
    DOCUMENT_INGESTION_JOB_TYPE,
    make_document_ingestion_handler,
)
from nexus.application.jobs.runner import BackgroundJobRunner
from nexus.application.jobs.scheduler import JobScheduler
from nexus.application.jobs.worker_pool import JobWorkerPool
from nexus.application.memory.memory_manager import MemoryManager
from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
from nexus.core.entities.job import Job, JobStatus
from nexus.core.exceptions import JobValidationError
from nexus.infrastructure.document_loaders.factory import build_document_loaders
from nexus.infrastructure.jobs.queue import InMemoryJobQueue
from nexus.infrastructure.persistence.models import Base
from nexus.infrastructure.persistence.repositories.job_repository import SQLAlchemyJobRepository
from nexus.infrastructure.persistence.session import create_engine, create_session_factory
from nexus.infrastructure.prompts.file_prompt_loader import FilePromptLoader
from tests.fakes.embedding_provider import FakeEmbeddingProvider
from tests.fakes.scripted_llm_provider import ScriptedLLMProvider
from tests.fakes.vector_store import FakeVectorStore
from tests.fakes.working_memory_store import FakeWorkingMemoryStore

REPO_PROMPTS_DIR = str(Path(__file__).resolve().parents[3] / "prompts")


def _think_reply(final_answer: str) -> str:
    return json.dumps(
        {
            "thought": "concluding",
            "action": None,
            "action_input": None,
            "final_answer": final_answer,
        }
    )


async def _wait_until(predicate, *, timeout: float = 5.0, interval: float = 0.02) -> None:
    elapsed = 0.0
    while not await predicate():
        await asyncio.sleep(interval)
        elapsed += interval
        if elapsed >= timeout:
            raise AssertionError("condition not met before timeout")


async def _is_terminal(repo, job_id) -> bool:
    job = await repo.get(job_id)
    return job is not None and job.status in (
        JobStatus.COMPLETED,
        JobStatus.FAILED,
        JobStatus.CANCELLED,
    )


@pytest.fixture
async def job_repository(tmp_path: Path) -> SQLAlchemyJobRepository:
    engine = create_engine(f"sqlite+aiosqlite:///{tmp_path / 'jobs.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = create_session_factory(engine)
    yield SQLAlchemyJobRepository(session_factory)
    await engine.dispose()


@pytest.mark.asyncio
async def test_document_ingestion_and_orchestration_jobs_run_end_to_end(
    job_repository, tmp_path: Path
) -> None:
    """Requirement 10's verification scenario: enqueue a document ingestion
    job and an orchestration job, both execute successfully through the
    real queue/runner/worker pool, and their results persist.
    """
    doc_path = tmp_path / "handbook.md"
    doc_path.write_text("# Handbook\n\nAll employees get unlimited paid time off.\n")

    vector_store = FakeVectorStore()
    memory_manager = MemoryManager(vector_store, FakeEmbeddingProvider(), FakeWorkingMemoryStore())
    ingestion_service = DocumentIngestionService(
        build_document_loaders(),
        build_chunking_strategy("paragraph", chunk_size=200),
        memory_manager,
        vector_store,
    )

    tool_registry = ToolRegistry()
    tool_executor = ToolExecutor(tool_registry)
    prompt_loader = FilePromptLoader(REPO_PROMPTS_DIR)
    llm = ScriptedLLMProvider(replies=[_think_reply("Recommendation: use Qdrant.")])
    agent_registry = build_agent_registry(
        llm, tool_executor, tool_registry, memory_manager, prompt_loader
    )
    planner = Planner(llm, prompt_loader)
    orchestrator = Orchestrator(agent_registry)

    handlers = JobHandlerRegistry()
    handlers.register(
        DOCUMENT_INGESTION_JOB_TYPE, make_document_ingestion_handler(ingestion_service)
    )
    handlers.register(ORCHESTRATION_JOB_TYPE, make_orchestration_handler(planner, orchestrator))

    queue = InMemoryJobQueue()
    runner = BackgroundJobRunner(job_repository, handlers, retry_backoff_seconds=0.0)
    pool = JobWorkerPool(queue, runner, worker_count=2)
    scheduler = JobScheduler(queue, job_repository)

    await pool.start()
    try:
        ingestion_job = Job(
            id=uuid4(),
            type=DOCUMENT_INGESTION_JOB_TYPE,
            payload={"path": str(doc_path)},
        )
        await scheduler.run_now(ingestion_job)

        # planner LLM only has 1 scripted reply — an orchestration job with a
        # single-task plan needs the planner to emit exactly one task.
        with_single_task_plan = json.dumps(
            [
                {
                    "title": "Recommend",
                    "description": "Pick a vector DB",
                    "agent_type": "general",
                    "depends_on": [],
                }
            ]
        )
        llm2 = ScriptedLLMProvider(
            replies=[with_single_task_plan, _think_reply("Recommendation: use Qdrant.")]
        )
        planner2 = Planner(llm2, prompt_loader)
        handlers.register(
            ORCHESTRATION_JOB_TYPE, make_orchestration_handler(planner2, orchestrator)
        )
        orchestration_job = Job(
            id=uuid4(),
            type=ORCHESTRATION_JOB_TYPE,
            payload={"objective": "Recommend a vector database"},
        )
        await scheduler.run_now(orchestration_job)

        async def both_terminal() -> bool:
            return await _is_terminal(job_repository, ingestion_job.id) and await _is_terminal(
                job_repository, orchestration_job.id
            )

        await _wait_until(both_terminal)
    finally:
        await pool.shutdown()

    completed_ingestion = await job_repository.get(ingestion_job.id)
    assert completed_ingestion.status == JobStatus.COMPLETED
    assert completed_ingestion.result["chunks_stored"] > 0
    assert completed_ingestion.result["is_duplicate"] is False

    completed_orchestration = await job_repository.get(orchestration_job.id)
    assert completed_orchestration.status == JobStatus.COMPLETED
    assert completed_orchestration.result["final_answer"] == "Recommendation: use Qdrant."
    assert completed_orchestration.result["completed_tasks"] == 1

    # Phase 10: the job result also carries full per-task detail (for the
    # Agent Playground's DAG view), not just counts.
    tasks = completed_orchestration.result["tasks"]
    assert len(tasks) == 1
    assert tasks[0]["status"] == "completed"
    assert tasks[0]["title"] == "Recommend"
    assert tasks[0]["dependencies"] == []
    assert tasks[0]["result"] == "Recommendation: use Qdrant."

    timeline = completed_orchestration.result["timeline"]
    assert len(timeline) == 1
    assert timeline[0]["success"] is True
    assert timeline[0]["agent_capability"] == "general"


@pytest.mark.asyncio
async def test_document_ingestion_job_rejects_missing_path(job_repository) -> None:
    handlers = JobHandlerRegistry()
    vector_store = FakeVectorStore()
    memory_manager = MemoryManager(vector_store, FakeEmbeddingProvider(), FakeWorkingMemoryStore())
    service = DocumentIngestionService(
        build_document_loaders(), build_chunking_strategy("paragraph"), memory_manager, vector_store
    )
    handlers.register(DOCUMENT_INGESTION_JOB_TYPE, make_document_ingestion_handler(service))

    runner = BackgroundJobRunner(job_repository, handlers)
    job = Job(id=uuid4(), type=DOCUMENT_INGESTION_JOB_TYPE, payload={})
    await job_repository.create(job)

    result = await runner.run(job)

    assert result.status == JobStatus.FAILED
    assert "path" in result.error


@pytest.mark.asyncio
async def test_transient_failures_retry_then_succeed_through_the_full_stack(job_repository) -> None:
    handlers = JobHandlerRegistry()
    attempts = {"count": 0}

    async def flaky_handler(payload: dict) -> dict:
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise RuntimeError("simulated transient failure")
        return {"ok": True}

    handlers.register("flaky", flaky_handler)
    queue = InMemoryJobQueue()
    runner = BackgroundJobRunner(job_repository, handlers, retry_backoff_seconds=0.0)
    pool = JobWorkerPool(queue, runner, worker_count=1)
    scheduler = JobScheduler(queue, job_repository)

    await pool.start()
    try:
        job = Job(id=uuid4(), type="flaky", max_retries=5)
        await scheduler.run_now(job)
        await _wait_until(lambda: _is_terminal(job_repository, job.id))
    finally:
        await pool.shutdown()

    completed = await job_repository.get(job.id)
    assert completed.status == JobStatus.COMPLETED
    assert completed.retry_count == 2
    assert attempts["count"] == 3


@pytest.mark.asyncio
async def test_validation_failure_becomes_failed_with_no_retries_through_the_full_stack(
    job_repository,
) -> None:
    handlers = JobHandlerRegistry()

    async def strict_handler(payload: dict) -> dict:
        raise JobValidationError("payload rejected")

    handlers.register("strict", strict_handler)
    queue = InMemoryJobQueue()
    runner = BackgroundJobRunner(job_repository, handlers, retry_backoff_seconds=0.0)
    pool = JobWorkerPool(queue, runner, worker_count=1)
    scheduler = JobScheduler(queue, job_repository)

    await pool.start()
    try:
        job = Job(id=uuid4(), type="strict", max_retries=5)
        await scheduler.run_now(job)
        await _wait_until(lambda: _is_terminal(job_repository, job.id))
    finally:
        await pool.shutdown()

    failed = await job_repository.get(job.id)
    assert failed.status == JobStatus.FAILED
    assert failed.retry_count == 0
    assert failed.error == "payload rejected"


@pytest.mark.asyncio
async def test_cancelling_a_pending_job_prevents_execution(job_repository) -> None:
    handlers = JobHandlerRegistry()
    calls = {"count": 0}

    async def handler(payload: dict) -> dict:
        calls["count"] += 1
        return {"ok": True}

    handlers.register("test", handler)
    queue = InMemoryJobQueue()
    runner = BackgroundJobRunner(job_repository, handlers)
    scheduler = JobScheduler(queue, job_repository)

    job = Job(id=uuid4(), type="test")
    await scheduler.schedule_delay(job, 0.3)  # stays PENDING for a bit
    await runner.cancel(job.id)

    pool = JobWorkerPool(queue, runner, worker_count=1)
    await pool.start()
    await asyncio.sleep(0.5)  # long enough for the delayed enqueue to have fired
    await pool.shutdown()

    cancelled = await job_repository.get(job.id)
    assert cancelled.status == JobStatus.CANCELLED
    assert calls["count"] == 0


@pytest.mark.asyncio
async def test_graceful_shutdown_lets_in_flight_jobs_finish(job_repository) -> None:
    handlers = JobHandlerRegistry()

    async def handler(payload: dict) -> dict:
        await asyncio.sleep(0.1)
        return {"ok": True}

    handlers.register("test", handler)
    queue = InMemoryJobQueue()
    runner = BackgroundJobRunner(job_repository, handlers)
    pool = JobWorkerPool(queue, runner, worker_count=1)
    scheduler = JobScheduler(queue, job_repository)

    await pool.start()
    job = Job(id=uuid4(), type="test")
    await scheduler.run_now(job)
    await asyncio.sleep(0.02)  # let the worker pick it up before we shut down

    await pool.shutdown()

    completed = await job_repository.get(job.id)
    assert completed.status == JobStatus.COMPLETED
    assert pool.is_running is False
