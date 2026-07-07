from fastapi import APIRouter

from nexus.interfaces.api.v1.deps import SettingsDep
from nexus.interfaces.api.v1.schemas.settings import SettingsOut

router = APIRouter(tags=["settings"])


@router.get("/settings", response_model=SettingsOut)
async def get_settings_view(settings: SettingsDep) -> SettingsOut:
    return SettingsOut(
        app_name=settings.app_name,
        environment=settings.environment,
        default_provider=settings.default_provider,
        routing_strategy=settings.routing_strategy,
        allow_cloud=settings.allow_cloud,
        local_only=settings.local_only,
        embedding_provider=settings.embedding_provider,
        embedding_model=settings.embedding_model,
        chunking_strategy=settings.chunking_strategy,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        job_worker_count=settings.job_worker_count,
        job_default_max_retries=settings.job_default_max_retries,
        job_retry_backoff_seconds=settings.job_retry_backoff_seconds,
        provider_unhealthy_threshold=settings.provider_unhealthy_threshold,
        provider_cooldown_seconds=settings.provider_cooldown_seconds,
    )
