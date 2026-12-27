from typing import Annotated

from fastapi import Depends, Request

from app.config import Settings
from app.service import IncidentService


def get_service(request: Request) -> IncidentService:
    return request.app.state.service


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


# Like type-hinting a service in a Laravel controller
ServiceDep = Annotated[IncidentService, Depends(get_service)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
