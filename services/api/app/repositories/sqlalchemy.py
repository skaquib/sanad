"""SQLAlchemy implementations of the repository ports."""

import uuid
from datetime import datetime, timedelta
from types import TracebackType
from typing import Any, Self

from sqlalchemy import Sequence, and_, case, func, or_, select, tuple_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm.exc import StaleDataError

from app.core.errors import IdempotencyKeyReuseError, VersionConflictError
from app.domain.enums import OPEN_STATUSES
from app.domain.sla import AT_RISK_WINDOW
from app.models import IdempotencyKey, OutboxMessage, RequestEvent, ServiceRequest
from app.repositories.interfaces import (
    AnalyticsRepository,
    EventRepository,
    IdempotencyRepository,
    OutboxRepository,
    RequestRepository,
)
from app.repositories.pagination import decode_cursor, encode_cursor
from app.schemas.requests import RequestFilters

REFERENCE_SEQ = Sequence("service_request_ref_seq")


class SqlRequestRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def next_reference(self, year: int) -> str:
        n = await self.session.scalar(select(REFERENCE_SEQ.next_value()))
        return f"SR-{year}-{int(n or 0):06d}"

    async def add(self, request: ServiceRequest) -> None:
        self.session.add(request)
        await self.session.flush()  # INSERT now, so child rows (events) can reference it

    async def get(self, tenant_id: str, request_id: uuid.UUID) -> ServiceRequest | None:
        # Tenant filter is applied HERE, so no caller can forget it.
        stmt = select(ServiceRequest).where(
            ServiceRequest.tenant_id == tenant_id, ServiceRequest.id == request_id
        )
        return await self.session.scalar(stmt)

    async def list(
        self, tenant_id: str, filters: RequestFilters, limit: int, cursor: str | None
    ) -> tuple[list[ServiceRequest], str | None]:
        stmt = select(ServiceRequest).where(ServiceRequest.tenant_id == tenant_id)
        if filters.statuses:
            stmt = stmt.where(ServiceRequest.status.in_(filters.statuses))
        if filters.priorities:
            stmt = stmt.where(ServiceRequest.priority.in_(filters.priorities))
        if filters.category:
            stmt = stmt.where(ServiceRequest.category == filters.category)
        if filters.q:
            like = f"%{filters.q}%"  # bound parameter → safe from SQL injection
            stmt = stmt.where(
                or_(ServiceRequest.reference.ilike(like), ServiceRequest.title.ilike(like))
            )
        if cursor:
            c_created, c_id = decode_cursor(cursor)
            stmt = stmt.where(
                tuple_(ServiceRequest.created_at, ServiceRequest.id) < tuple_(c_created, c_id)
            )
        stmt = stmt.order_by(ServiceRequest.created_at.desc(), ServiceRequest.id.desc()).limit(
            limit + 1  # fetch one extra row to know if there is a next page
        )
        rows = list((await self.session.scalars(stmt)).all())
        next_cursor = None
        if len(rows) > limit:
            rows = rows[:limit]
            last = rows[-1]
            next_cursor = encode_cursor(last.created_at, last.id)
        return rows, next_cursor


class SqlEventRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, event: RequestEvent) -> None:
        self.session.add(event)

    async def list_for_request(self, tenant_id: str, request_id: uuid.UUID) -> list[RequestEvent]:
        stmt = (
            select(RequestEvent)
            .where(RequestEvent.tenant_id == tenant_id, RequestEvent.request_id == request_id)
            .order_by(RequestEvent.created_at.asc())
        )
        return list((await self.session.scalars(stmt)).all())


class SqlAnalyticsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def summary(self, tenant_id: str, now: datetime) -> dict[str, Any]:
        sr = ServiceRequest
        open_filter = and_(sr.tenant_id == tenant_id, sr.status.in_(OPEN_STATUSES))

        by_status = dict(
            (
                await self.session.execute(
                    select(sr.status, func.count()).where(open_filter).group_by(sr.status)
                )
            )
            .tuples()
            .all()
        )
        by_priority = dict(
            (
                await self.session.execute(
                    select(sr.priority, func.count()).where(open_filter).group_by(sr.priority)
                )
            )
            .tuples()
            .all()
        )
        counts = (
            await self.session.execute(
                select(
                    func.count(case((sr.sla_due_at < now, 1))),
                    func.count(
                        case((and_(sr.sla_due_at >= now, sr.sla_due_at <= now + AT_RISK_WINDOW), 1))
                    ),
                ).where(open_filter)
            )
        ).one()
        avg_seconds = await self.session.scalar(
            select(func.avg(func.extract("epoch", sr.resolved_at - sr.created_at))).where(
                sr.tenant_id == tenant_id,
                sr.resolved_at.is_not(None),
                sr.resolved_at >= now - timedelta(days=30),
            )
        )
        return {
            "total_open": sum(by_status.values()),
            "by_status": {str(k): v for k, v in by_status.items()},
            "by_priority": {str(k): v for k, v in by_priority.items()},
            "breached_open": counts[0],
            "at_risk_open": counts[1],
            "avg_resolution_hours": round(float(avg_seconds) / 3600, 2) if avg_seconds else None,
        }

    async def trend(self, tenant_id: str, days: int, now: datetime) -> list[dict[str, Any]]:
        sr = ServiceRequest
        start = (now - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)

        async def daily(column: Any, *extra: Any) -> dict[Any, int]:
            day = func.date_trunc("day", column)
            stmt = (
                select(day, func.count())
                .where(sr.tenant_id == tenant_id, column >= start, column <= now, *extra)
                .group_by(day)
            )
            return {d.date(): c for d, c in (await self.session.execute(stmt)).tuples().all()}

        created = await daily(sr.created_at)
        resolved = await daily(sr.resolved_at)
        # Breached on a day = due that day and (still open past due, or resolved late)
        breached = await daily(
            sr.sla_due_at,
            or_(
                and_(sr.resolved_at.is_(None), sr.status.in_(OPEN_STATUSES)),
                sr.resolved_at > sr.sla_due_at,
            ),
        )
        points = []
        for i in range(days):
            d = (start + timedelta(days=i)).date()
            points.append(
                {
                    "date": d,
                    "created": created.get(d, 0),
                    "resolved": resolved.get(d, 0),
                    "breached": breached.get(d, 0),
                }
            )
        return points


class SqlOutboxRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, message: OutboxMessage) -> None:
        self.session.add(message)


class SqlIdempotencyRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, tenant_id: str, key: str) -> IdempotencyKey | None:
        return await self.session.get(IdempotencyKey, (tenant_id, key))

    async def add(self, record: IdempotencyKey) -> None:
        self.session.add(record)


class SqlAlchemyUnitOfWork:
    # Typed as the ports, so the UoW satisfies the UnitOfWork protocol.
    requests: RequestRepository
    events: EventRepository
    analytics: AnalyticsRepository
    outbox: OutboxRepository
    idempotency: IdempotencyRepository

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def __aenter__(self) -> Self:
        self.session = self._session_factory()
        self.requests = SqlRequestRepository(self.session)
        self.events = SqlEventRepository(self.session)
        self.analytics = SqlAnalyticsRepository(self.session)
        self.outbox = SqlOutboxRepository(self.session)
        self.idempotency = SqlIdempotencyRepository(self.session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            await self.rollback()
        await self.session.close()

    async def commit(self) -> None:
        try:
            await self.session.commit()
        except StaleDataError as exc:
            # Another transaction changed the row between our read and our write.
            await self.rollback()
            raise VersionConflictError() from exc
        except IntegrityError as exc:
            # e.g. two concurrent POSTs with the same Idempotency-Key: the second loses the race.
            await self.rollback()
            raise IdempotencyKeyReuseError("Concurrent request with the same key") from exc

    async def rollback(self) -> None:
        await self.session.rollback()
