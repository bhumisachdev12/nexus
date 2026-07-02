from typing import Annotated

from fastapi import Depends

from nexus.config.container import Container, get_container
from nexus.config.settings import Settings


def get_settings_dep(container: Annotated[Container, Depends(get_container)]) -> Settings:
    return container.settings


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]
