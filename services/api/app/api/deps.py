"""FastAPI dependency injection wiring.

Routes declare what they need (a service, the current user). This module builds it.
Tests swap any of these with app.dependency_overrides.
"""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request

from app.core.config import Settings, get_settings
from app.core.security import Principal, dev_principal
from app.repositories.sqlalchemy import SqlAlchemyUnitOfWork
from app.services.analytics import AnalyticsService
from app.services.requests import RequestService

SettingsDep = Annotated[Settings, Depends(get_settings)]


async def get_uow(request: Request) -> AsyncIterator[SqlAlchemyUnitOfWork]:
    async with SqlAlchemyUnitOfWork(request.app.state.session_factory) as uow:
        yield uow


UowDep = Annotated[SqlAlchemyUnitOfWork, Depends(get_uow)]


async def get_principal(settings: SettingsDep) -> Principal:
    # Phase 2: everyone is the local dev user. Phase 3 replaces this with JWT validation.
    return dev_principal(settings.default_tenant)


PrincipalDep = Annotated[Principal, Depends(get_principal)]


def get_request_service(uow: UowDep) -> RequestService:
    return RequestService(uow)


def get_analytics_service(uow: UowDep) -> AnalyticsService:
    return AnalyticsService(uow)


RequestServiceDep = Annotated[RequestService, Depends(get_request_service)]
AnalyticsServiceDep = Annotated[AnalyticsService, Depends(get_analytics_service)]
