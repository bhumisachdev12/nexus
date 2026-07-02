from dataclasses import dataclass
from functools import lru_cache

from nexus.config.settings import Settings, get_settings


@dataclass(frozen=True)
class Container:
    """Composition root: constructs adapters and wires them into use cases.

    Empty for now — Phase 1+ will populate this with concrete port
    implementations (LLM provider, repositories, vector store, etc.) as
    they're introduced, keeping construction out of `core`/`application`.
    """

    settings: Settings


@lru_cache
def get_container() -> Container:
    return Container(settings=get_settings())
