import asyncio

import pytest
from sqlalchemy import func, select

from app.core.errors import VersionConflictError
from app.domain.enums import Category, Priority, Role
from app.models import OutboxMessage
from app.repositories.sqlalchemy import SqlAlchemyUnitOfWork
from app.schemas.requests import RequestFilters, ServiceRequestCreate, ServiceRequestUpdate
from app.services.analytics import AnalyticsService
from app.services.requests import RequestService
from tests.conftest import make_principal

pytestmark = pytest.mark.integration

AGENT = make_principal(Role.AGENT, Role.REQUESTER)
BODY = ServiceRequestCreate(
    title="Integration test request",
    category=Category.PERMIT,
    priority=Priority.MEDIUM,
    requester_name="Test",
    requester_email="test@example.ae",
)


async def test_create_writes_request_event_and_outbox_atomically(session_factory):
    async with SqlAlchemyUnitOfWork(session_factory) as uow:
        req = await RequestService(uow).create(AGENT, BODY)

    async with session_factory() as s:
        outbox = await s.scalar(select(func.count()).select_from(OutboxMessage))
    assert req.reference.startswith("SR-")
    assert outbox == 1


async def test_cursor_pagination_on_real_index(session_factory):
    for i in range(7):
        async with SqlAlchemyUnitOfWork(session_factory) as uow:
            await RequestService(uow).create(AGENT, BODY.model_copy(update={"title": f"Req {i}"}))

    seen, cursor = [], None
    while True:
        async with SqlAlchemyUnitOfWork(session_factory) as uow:
            rows, cursor = await RequestService(uow).search(AGENT, RequestFilters(), 3, cursor)
        seen += [r.title for r in rows]
        if cursor is None:
            break
    assert len(seen) == 7 and len(set(seen)) == 7


async def test_concurrent_updates_one_wins_one_gets_conflict(session_factory):
    async with SqlAlchemyUnitOfWork(session_factory) as uow:
        rid = (await RequestService(uow).create(AGENT, BODY)).id

    async def update(team: str) -> str:
        async with SqlAlchemyUnitOfWork(session_factory) as uow:
            try:
                await RequestService(uow).update(
                    AGENT, rid, ServiceRequestUpdate(version=1, team=team)
                )
                return "ok"
            except VersionConflictError:
                return "conflict"

    results = await asyncio.gather(update("roads"), update("parks"))
    assert sorted(results) == ["conflict", "ok"]


async def test_analytics_sql_runs_on_postgres(session_factory):
    async with SqlAlchemyUnitOfWork(session_factory) as uow:
        await RequestService(uow).create(AGENT, BODY)
    async with SqlAlchemyUnitOfWork(session_factory) as uow:
        summary = await AnalyticsService(uow, summary_ttl=0).summary(AGENT)
        trend = await AnalyticsService(uow, trend_ttl=0).trend(AGENT, 7)
    assert summary.total_open == 1
    assert len(trend.points) == 7
    assert sum(p.created for p in trend.points) == 1
