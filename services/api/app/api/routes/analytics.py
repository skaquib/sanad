from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import AnalyticsServiceDep, PrincipalDep
from app.schemas.analytics import AnalyticsSummary, AnalyticsTrend

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


@router.get("/summary", response_model=AnalyticsSummary, operation_id="getAnalyticsSummary")
async def summary(principal: PrincipalDep, service: AnalyticsServiceDep) -> AnalyticsSummary:
    return await service.summary(principal)


@router.get("/trend", response_model=AnalyticsTrend, operation_id="getAnalyticsTrend")
async def trend(
    principal: PrincipalDep,
    service: AnalyticsServiceDep,
    days: Annotated[int, Query(ge=1, le=90)] = 30,
) -> AnalyticsTrend:
    return await service.trend(principal, days)
