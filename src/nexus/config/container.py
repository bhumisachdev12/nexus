from dataclasses import dataclass
from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from nexus.agents.factory import build_agent_registry
from nexus.agents.orchestration_job import ORCHESTRATION_JOB_TYPE, make_orchestration_handler
from nexus.agents.orchestrator import Orchestrator
from nexus.agents.planner import Planner
from nexus.agents.registry import AgentRegistry
from nexus.application.documents.chunking import ChunkingStrategy, build_chunking_strategy
from nexus.application.documents.ingestion_service import DocumentIngestionService
from nexus.application.jobs.handler_registry import JobHandlerRegistry
from nexus.application.jobs.handlers import (
    DOCUMENT_INGESTION_JOB_TYPE,
    make_document_ingestion_handler,
)
from nexus.application.jobs.runner import BackgroundJobRunner
from nexus.application.jobs.scheduler import JobScheduler
from nexus.application.jobs.worker_pool import JobWorkerPool
from nexus.application.llm.provider_registry import ProviderRegistry
from nexus.application.llm.router import LLMRouter
from nexus.application.llm.routing.factory import build_routing_strategy
from nexus.application.memory.memory_manager import MemoryManager
from nexus.application.tools.tool_executor import ToolExecutor
from nexus.application.tools.tool_registry import ToolRegistry
from nexus.config.settings import Settings, get_settings
from nexus.core.ports.document_loader import DocumentLoader
from nexus.core.ports.embedding_provider import EmbeddingProvider
from nexus.core.ports.job_queue import JobQueue
from nexus.core.ports.job_repository import JobRepository
from nexus.core.ports.prompt_loader import PromptLoader
from nexus.core.ports.vector_store import VectorStore
from nexus.core.ports.working_memory_store import WorkingMemoryStore
from nexus.infrastructure.document_loaders.factory import build_document_loaders
from nexus.infrastructure.embeddings.factory import build_embedding_provider
from nexus.infrastructure.jobs.queue import InMemoryJobQueue
from nexus.infrastructure.llm.provider_factory import build_provider_registry
from nexus.infrastructure.mcp.registry import MCPRegistry
from nexus.infrastructure.memory.working_memory_store import InMemoryWorkingMemoryStore
from nexus.infrastructure.persistence.repositories.job_repository import SQLAlchemyJobRepository
from nexus.infrastructure.persistence.session import create_engine, create_session_factory
from nexus.infrastructure.prompts.file_prompt_loader import FilePromptLoader
from nexus.infrastructure.tools.factory import build_default_registry
from nexus.infrastructure.vector_store.factory import build_vector_store


@dataclass(frozen=True)
class Container:
    """Composition root: holds the singletons that adapters are built from.

    Per-request objects for chat (DB sessions, repositories, use cases)
    are *not* stored here — they're constructed fresh per request in
    `interfaces/api/v1/deps.py`. `ToolRegistry`/`ToolExecutor`/
    `MemoryManager`/`AgentRegistry`/etc *are* held here as singletons: this
    phase's job system needs ready-to-use instances at handler-registration
    time (a background worker has no "request" to build them per-call),
    which is what finally justifies promoting `MemoryManager` and the full
    agent stack out of "construct on demand" (Phases 2-7's precedent) into
    real container singletons.

    `mcp_registry` is still constructed empty — no MCP server connects at
    startup (see docs/mcp.md); that's unrelated to this phase.

    `job_worker_pool` is constructed but **not started** — starting it
    (spinning up worker tasks) is a side effect that shouldn't happen just
    from building the container/settings singleton. Call `await
    container.job_worker_pool.start()` explicitly (e.g. a future FastAPI
    lifespan hook, or directly in tests).

    `llm_router` replaces the single-provider `llm_provider` field from
    Phases 1-8: `LLMRouter` implements the `LLMProvider` Protocol itself,
    so every consumer that used to receive a raw provider (`agent_registry`,
    `planner`, the chat use cases via `deps.py`) now receives the router
    instead, with no change to their own code. `provider_registry` is
    exposed separately so future code (health dashboards, admin endpoints)
    can inspect provider metadata/status without going through the router.
    """

    settings: Settings
    session_factory: async_sessionmaker[AsyncSession]
    provider_registry: ProviderRegistry
    llm_router: LLMRouter
    embedding_provider: EmbeddingProvider
    vector_store: VectorStore
    working_memory_store: WorkingMemoryStore
    tool_registry: ToolRegistry
    tool_executor: ToolExecutor
    mcp_registry: MCPRegistry
    prompt_loader: PromptLoader
    document_loaders: dict[str, DocumentLoader]
    chunking_strategy: ChunkingStrategy
    memory_manager: MemoryManager
    document_ingestion_service: DocumentIngestionService
    agent_registry: AgentRegistry
    planner: Planner
    orchestrator: Orchestrator
    job_repository: JobRepository
    job_queue: JobQueue
    job_handler_registry: JobHandlerRegistry
    job_runner: BackgroundJobRunner
    job_scheduler: JobScheduler
    job_worker_pool: JobWorkerPool


def build_container(settings: Settings | None = None) -> Container:
    settings = settings or get_settings()
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)

    tool_registry = build_default_registry(settings)
    tool_executor = ToolExecutor(tool_registry)
    vector_store = build_vector_store(settings)
    embedding_provider = build_embedding_provider(settings)
    working_memory_store = InMemoryWorkingMemoryStore()
    memory_manager = MemoryManager(vector_store, embedding_provider, working_memory_store)
    provider_registry = build_provider_registry(settings)
    routing_strategy = build_routing_strategy(settings)
    llm_router = LLMRouter(
        provider_registry,
        routing_strategy,
        local_only=settings.local_only or not settings.allow_cloud,
        default_model=settings.default_model or None,
    )
    prompt_loader = FilePromptLoader(settings.prompts_dir)
    document_loaders = build_document_loaders()
    chunking_strategy = build_chunking_strategy(
        settings.chunking_strategy, settings.chunk_size, settings.chunk_overlap
    )

    document_ingestion_service = DocumentIngestionService(
        document_loaders, chunking_strategy, memory_manager, vector_store
    )
    agent_registry = build_agent_registry(
        llm_router, tool_executor, tool_registry, memory_manager, prompt_loader
    )
    planner = Planner(llm_router, prompt_loader)
    orchestrator = Orchestrator(agent_registry)

    job_repository = SQLAlchemyJobRepository(session_factory)
    job_handler_registry = JobHandlerRegistry()
    job_handler_registry.register(
        DOCUMENT_INGESTION_JOB_TYPE, make_document_ingestion_handler(document_ingestion_service)
    )
    job_handler_registry.register(
        ORCHESTRATION_JOB_TYPE, make_orchestration_handler(planner, orchestrator)
    )
    job_queue = InMemoryJobQueue(max_size=settings.job_queue_max_size)
    job_runner = BackgroundJobRunner(
        job_repository,
        job_handler_registry,
        default_max_retries=settings.job_default_max_retries,
        retry_backoff_seconds=settings.job_retry_backoff_seconds,
    )

    return Container(
        settings=settings,
        session_factory=session_factory,
        provider_registry=provider_registry,
        llm_router=llm_router,
        embedding_provider=embedding_provider,
        vector_store=vector_store,
        working_memory_store=working_memory_store,
        tool_registry=tool_registry,
        tool_executor=tool_executor,
        mcp_registry=MCPRegistry(tool_registry),
        prompt_loader=prompt_loader,
        document_loaders=document_loaders,
        chunking_strategy=chunking_strategy,
        memory_manager=memory_manager,
        document_ingestion_service=document_ingestion_service,
        agent_registry=agent_registry,
        planner=planner,
        orchestrator=orchestrator,
        job_repository=job_repository,
        job_queue=job_queue,
        job_handler_registry=job_handler_registry,
        job_runner=job_runner,
        job_scheduler=JobScheduler(job_queue, job_repository),
        job_worker_pool=JobWorkerPool(
            job_queue, job_runner, worker_count=settings.job_worker_count
        ),
    )


@lru_cache
def get_container() -> Container:
    return build_container()
