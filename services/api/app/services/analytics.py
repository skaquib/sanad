from typing import Any

from app.core.cache import Cache, InMemoryCache, cached
from app.core.security import Principal
from app.domain.enums import Role
from app.repositories.interfaces import UnitOfWork
from app.schemas.analytics import AnalyticsSummary, AnalyticsTrend, TrendPoint
from app.services.requests import Clock, utc_clock


class AnalyticsService:
    def __init__(
        self,
        uow: UnitOfWork,
        cache: Cache | None = None,
        summary_ttl: int = 5,
        trend_ttl: int = 60,
        clock: Clock = utc_clock,
    ) -> None:
        self.uow = uow
        self.cache = cache or InMemoryCache()
        self.summary_ttl = summary_ttl
        self.trend_ttl = trend_ttl
        self.clock = clock

    async def summary(self, principal: Principal) -> AnalyticsSummary:
        principal.require(Role.AGENT, Role.MANAGER)

        async def load() -> dict[str, Any]:
            now = self.clock()
            data = await self.uow.analytics.summary(principal.tenant_id, now)
            return {**data, "generated_at": now.isoformat()}

        # Cache key is per tenant: one tenant must never see another tenant's numbers.
        key = f"analytics:summary:{principal.tenant_id}"
        return AnalyticsSummary.model_validate(
            await cached(self.cache, key, self.summary_ttl, load)
        )

    async def trend(self, principal: Principal, days: int) -> AnalyticsTrend:
        principal.require(Role.AGENT, Role.MANAGER)

        async def load() -> list[dict[str, Any]]:
            points = await self.uow.analytics.trend(principal.tenant_id, days, self.clock())
            return [{**p, "date": str(p["date"])} for p in points]

        key = f"analytics:trend:{principal.tenant_id}:{days}"
        points = await cached(self.cache, key, self.trend_ttl, load)
        return AnalyticsTrend(days=days, points=[TrendPoint.model_validate(p) for p in points])
