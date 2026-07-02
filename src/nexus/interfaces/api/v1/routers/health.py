from fastapi import APIRouter

from nexus.interfaces.api.v1.deps import SettingsDep
from nexus.interfaces.api.v1.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def get_health(settings: SettingsDep) -> HealthResponse:
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        environment=settings.environment,
    )
