"""FastAPI dependency injection wiring.

Routes declare what they need (a service, the current user). This module builds it.
Tests swap any of these with app.dependency_overrides.
"""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings, get_settings
from app.core.errors import RateLimitedError, UnauthorizedError
from app.core.security import Principal, dev_principal
from app.repositories.sqlalchemy import SqlAlchemyUnitOfWork
from app.services.analytics import AnalyticsService
from app.services.requests import RequestService

SettingsDep = Annotated[Settings, Depends(get_settings)]
_bearer = HTTPBearer(auto_error=False)


async def get_uow(request: Request) -> AsyncIterator[SqlAlchemyUnitOfWork]:
    async with SqlAlchemyUnitOfWork(request.app.state.session_factory) as uow:
        yield uow


UowDep = Annotated[SqlAlchemyUnitOfWork, Depends(get_uow)]


async def get_principal(
    request: Request,
    settings: SettingsDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Principal:
    if settings.auth_mode == "dev":
        return dev_principal(settings.default_tenant)

    token = credentials.credentials if credentials else None
    # Browsers' EventSource API cannot send headers,
    # so the SSE endpoint alone accepts ?access_token=
    if token is None and request.url.path == "/api/v1/stream":
        token = request.query_params.get("access_token")
    if not token:
        raise UnauthorizedError("Missing bearer token")
    principal: Principal = await request.app.state.jwt_verifier.verify(token)
    return principal


PrincipalDep = Annotated[Principal, Depends(get_principal)]


async def enforce_rate_limit(
    request: Request, principal: PrincipalDep, settings: SettingsDep
) -> None:
    key = f"rl:{principal.tenant_id}:{principal.subject}"
    allowed, retry_after = await request.app.state.rate_limiter.hit(
        key, settings.rate_limit_per_minute
    )
    if not allowed:
        raise RateLimitedError(retry_after)


def get_request_service(uow: UowDep) -> RequestService:
    return RequestService(uow)


def get_analytics_service(uow: UowDep, request: Request, settings: SettingsDep) -> AnalyticsService:
    return AnalyticsService(
        uow, cache=request.app.state.cache, summary_ttl=settings.analytics_cache_seconds
    )


RequestServiceDep = Annotated[RequestService, Depends(get_request_service)]
AnalyticsServiceDep = Annotated[AnalyticsService, Depends(get_analytics_service)]
