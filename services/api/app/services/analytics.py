from app.core.security import Principal
from app.domain.enums import Role
from app.repositories.interfaces import UnitOfWork
from app.schemas.analytics import AnalyticsSummary, AnalyticsTrend, TrendPoint
from app.services.requests import Clock, utc_clock


class AnalyticsService:
    def __init__(self, uow: UnitOfWork, clock: Clock = utc_clock) -> None:
        self.uow = uow
        self.clock = clock

    async def summary(self, principal: Principal) -> AnalyticsSummary:
        principal.require(Role.AGENT, Role.MANAGER)
        now = self.clock()
        data = await self.uow.analytics.summary(principal.tenant_id, now)
        return AnalyticsSummary(**data, generated_at=now)

    async def trend(self, principal: Principal, days: int) -> AnalyticsTrend:
        principal.require(Role.AGENT, Role.MANAGER)
        points = await self.uow.analytics.trend(principal.tenant_id, days, self.clock())
        return AnalyticsTrend(days=days, points=[TrendPoint(**p) for p in points])
