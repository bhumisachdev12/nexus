from dataclasses import dataclass
from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from nexus.config.settings import Settings, get_settings
from nexus.core.ports.embedding_provider import EmbeddingProvider
from nexus.core.ports.llm_provider import LLMProvider
from nexus.core.ports.vector_store import VectorStore
from nexus.core.ports.working_memory_store import WorkingMemoryStore
from nexus.infrastructure.embeddings.factory import build_embedding_provider
from nexus.infrastructure.llm.factory import build_llm_provider
from nexus.infrastructure.memory.working_memory_store import InMemoryWorkingMemoryStore
from nexus.infrastructure.persistence.session import create_engine, create_session_factory
from nexus.infrastructure.vector_store.factory import build_vector_store


@dataclass(frozen=True)
class Container:
    """Composition root: holds the singletons that adapters are built from.

    Per-request objects (DB sessions, repositories, use cases) are *not*
    stored here — they're constructed fresh per request in
    `interfaces/api/v1/deps.py`, using the singletons this container owns.

    `MemoryManager`/`MemoryConsolidationService` aren't wired here yet —
    Phase 2 has no HTTP consumer for them. Future phases construct them
    from `vector_store` + `embedding_provider` + `working_memory_store`
    directly, the same way `SendMessageUseCase` is built in `deps.py`.
    """

    settings: Settings
    session_factory: async_sessionmaker[AsyncSession]
    llm_provider: LLMProvider
    embedding_provider: EmbeddingProvider
    vector_store: VectorStore
    working_memory_store: WorkingMemoryStore


def build_container(settings: Settings | None = None) -> Container:
    settings = settings or get_settings()
    engine = create_engine(settings.database_url)
    return Container(
        settings=settings,
        session_factory=create_session_factory(engine),
        llm_provider=build_llm_provider(settings),
        embedding_provider=build_embedding_provider(settings),
        vector_store=build_vector_store(settings),
        working_memory_store=InMemoryWorkingMemoryStore(),
    )


@lru_cache
def get_container() -> Container:
    return build_container()
