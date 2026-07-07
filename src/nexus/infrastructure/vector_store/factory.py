from nexus.config.settings import Settings
from nexus.core.ports.vector_store import VectorStore
from nexus.infrastructure.vector_store.chroma_store import ChromaVectorStore


def build_vector_store(settings: Settings) -> VectorStore:
    """Select and construct the configured vector store.

    Only Chroma exists today; adding Qdrant/pgvector later means a new
    branch here and a new adapter, not a change to anything that calls
    `VectorStore` — mirrors `infrastructure/llm/provider_factory.py`.
    """
    return ChromaVectorStore(
        persist_directory=settings.chroma_persist_dir,
        collection_name=settings.chroma_collection_name,
    )
