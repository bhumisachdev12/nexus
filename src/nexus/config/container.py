from dataclasses import dataclass
from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from nexus.config.settings import Settings, get_settings
from nexus.core.ports.llm_provider import LLMProvider
from nexus.infrastructure.llm.factory import build_llm_provider
from nexus.infrastructure.persistence.session import create_engine, create_session_factory


@dataclass(frozen=True)
class Container:
    """Composition root: holds the singletons that adapters are built from.

    Per-request objects (DB sessions, repositories, use cases) are *not*
    stored here — they're constructed fresh per request in
    `interfaces/api/v1/deps.py`, using the singletons this container owns.
    """

    settings: Settings
    session_factory: async_sessionmaker[AsyncSession]
    llm_provider: LLMProvider


def build_container(settings: Settings | None = None) -> Container:
    settings = settings or get_settings()
    engine = create_engine(settings.database_url)
    return Container(
        settings=settings,
        session_factory=create_session_factory(engine),
        llm_provider=build_llm_provider(settings),
    )


@lru_cache
def get_container() -> Container:
    return build_container()
