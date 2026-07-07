from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from nexus.application.chat.conversation_context import ConversationContextService
from nexus.application.chat.send_message import SendMessageUseCase
from nexus.application.chat.stream_message import StreamMessageUseCase
from nexus.application.documents.ingestion_service import DocumentIngestionService
from nexus.application.jobs.scheduler import JobScheduler
from nexus.application.llm.provider_registry import ProviderRegistry
from nexus.application.memory.memory_manager import MemoryManager
from nexus.config.container import Container, get_container
from nexus.config.settings import Settings
from nexus.core.ports.conversation_repository import ConversationRepository
from nexus.core.ports.document_loader import DocumentLoader
from nexus.core.ports.job_repository import JobRepository
from nexus.core.ports.llm_provider import LLMProvider
from nexus.infrastructure.mcp.registry import MCPRegistry
from nexus.infrastructure.persistence.repositories.conversation_repository import (
    SQLAlchemyConversationRepository,
)

ContainerDep = Annotated[Container, Depends(get_container)]


def get_settings_dep(container: ContainerDep) -> Settings:
    return container.settings


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]


async def get_db_session(container: ContainerDep) -> AsyncIterator[AsyncSession]:
    async with container.session_factory() as session:
        yield session


DbSessionDep = Annotated[AsyncSession, Depends(get_db_session)]


def get_conversation_repository(session: DbSessionDep) -> ConversationRepository:
    return SQLAlchemyConversationRepository(session)


ConversationRepositoryDep = Annotated[ConversationRepository, Depends(get_conversation_repository)]


def get_llm_provider(container: ContainerDep) -> LLMProvider:
    """Returns the `LLMRouter`, not any single provider — `LLMRouter`
    implements the `LLMProvider` Protocol itself, so callers (the chat
    use cases) don't need to know or care that routing happens underneath.
    """
    return container.llm_router


LLMProviderDep = Annotated[LLMProvider, Depends(get_llm_provider)]


def get_conversation_context(repo: ConversationRepositoryDep) -> ConversationContextService:
    return ConversationContextService(repo)


ConversationContextDep = Annotated[ConversationContextService, Depends(get_conversation_context)]


def get_send_message_use_case(
    context: ConversationContextDep, llm_provider: LLMProviderDep
) -> SendMessageUseCase:
    return SendMessageUseCase(context, llm_provider)


SendMessageUseCaseDep = Annotated[SendMessageUseCase, Depends(get_send_message_use_case)]


def get_stream_message_use_case(
    context: ConversationContextDep, llm_provider: LLMProviderDep
) -> StreamMessageUseCase:
    return StreamMessageUseCase(context, llm_provider)


StreamMessageUseCaseDep = Annotated[StreamMessageUseCase, Depends(get_stream_message_use_case)]


def get_memory_manager(container: ContainerDep) -> MemoryManager:
    return container.memory_manager


MemoryManagerDep = Annotated[MemoryManager, Depends(get_memory_manager)]


def get_document_ingestion_service(container: ContainerDep) -> DocumentIngestionService:
    return container.document_ingestion_service


DocumentIngestionServiceDep = Annotated[
    DocumentIngestionService, Depends(get_document_ingestion_service)
]


def get_document_loaders(container: ContainerDep) -> dict[str, DocumentLoader]:
    return container.document_loaders


DocumentLoadersDep = Annotated[dict[str, DocumentLoader], Depends(get_document_loaders)]


def get_job_repository(container: ContainerDep) -> JobRepository:
    return container.job_repository


JobRepositoryDep = Annotated[JobRepository, Depends(get_job_repository)]


def get_job_scheduler(container: ContainerDep) -> JobScheduler:
    return container.job_scheduler


JobSchedulerDep = Annotated[JobScheduler, Depends(get_job_scheduler)]


def get_provider_registry(container: ContainerDep) -> ProviderRegistry:
    return container.provider_registry


ProviderRegistryDep = Annotated[ProviderRegistry, Depends(get_provider_registry)]


def get_mcp_registry(container: ContainerDep) -> MCPRegistry:
    return container.mcp_registry


MCPRegistryDep = Annotated[MCPRegistry, Depends(get_mcp_registry)]
