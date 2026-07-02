from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from nexus.application.chat.conversation_context import ConversationContextService
from nexus.application.chat.send_message import SendMessageUseCase
from nexus.application.chat.stream_message import StreamMessageUseCase
from nexus.config.container import Container, get_container
from nexus.config.settings import Settings
from nexus.core.ports.conversation_repository import ConversationRepository
from nexus.core.ports.llm_provider import LLMProvider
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
    return container.llm_provider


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
