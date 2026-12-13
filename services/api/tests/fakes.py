"""In-memory fakes for the repository ports. Fast, deterministic, no database."""

import uuid
from datetime import datetime
from types import TracebackType
from typing import Any, Self

from app.core.errors import VersionConflictError
from app.models import IdempotencyKey, OutboxMessage, RequestEvent, ServiceRequest
from app.repositories.pagination import decode_cursor, encode_cursor
from app.schemas.requests import RequestFilters


class FakeRequestRepository:
    def __init__(self) -> None:
        self.rows: dict[uuid.UUID, ServiceRequest] = {}
        self._seq = 0

    async def next_reference(self, year: int) -> str:
        self._seq += 1
        return f"SR-{year}-{self._seq:06d}"

    async def add(self, request: ServiceRequest) -> None:
        self.rows[request.id] = request

    async def get(self, tenant_id: str, request_id: uuid.UUID) -> ServiceRequest | None:
        row = self.rows.get(request_id)
        return row if row and row.tenant_id == tenant_id else None

    async def list(
        self, tenant_id: str, filters: RequestFilters, limit: int, cursor: str | None
    ) -> tuple[list[ServiceRequest], str | None]:
        rows = [r for r in self.rows.values() if r.tenant_id == tenant_id]
        if filters.statuses:
            rows = [r for r in rows if r.status in filters.statuses]
        if filters.priorities:
            rows = [r for r in rows if r.priority in filters.priorities]
        if filters.category:
            rows = [r for r in rows if r.category == filters.category]
        if filters.q:
            q = filters.q.lower()
            rows = [r for r in rows if q in r.title.lower() or q in r.reference.lower()]
        rows.sort(key=lambda r: (r.created_at, r.id), reverse=True)
        if cursor:
            c = decode_cursor(cursor)
            rows = [r for r in rows if (r.created_at, r.id) < c]
        page = rows[: limit + 1]
        if len(page) > limit:
            page = page[:limit]
            return page, encode_cursor(page[-1].created_at, page[-1].id)
        return page, None


class FakeEventRepository:
    def __init__(self) -> None:
        self.rows: list[RequestEvent] = []

    async def add(self, event: RequestEvent) -> None:
        self.rows.append(event)

    async def list_for_request(self, tenant_id: str, request_id: uuid.UUID) -> list[RequestEvent]:
        return [e for e in self.rows if e.tenant_id == tenant_id and e.request_id == request_id]


class FakeAnalyticsRepository:
    def __init__(self, summary: dict[str, Any] | None = None) -> None:
        self._summary = summary or {
            "total_open": 0,
            "by_status": {},
            "by_priority": {},
            "breached_open": 0,
            "at_risk_open": 0,
            "avg_resolution_hours": None,
        }

    async def summary(self, tenant_id: str, now: datetime) -> dict[str, Any]:
        return self._summary

    async def trend(self, tenant_id: str, days: int, now: datetime) -> list[dict[str, Any]]:
        return []


class FakeOutboxRepository:
    def __init__(self) -> None:
        self.rows: list[OutboxMessage] = []

    async def add(self, message: OutboxMessage) -> None:
        self.rows.append(message)


class FakeIdempotencyRepository:
    def __init__(self) -> None:
        self.rows: dict[tuple[str, str], IdempotencyKey] = {}

    async def get(self, tenant_id: str, key: str) -> IdempotencyKey | None:
        return self.rows.get((tenant_id, key))

    async def add(self, record: IdempotencyKey) -> None:
        self.rows[(record.tenant_id, record.key)] = record


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.requests = FakeRequestRepository()
        self.events = FakeEventRepository()
        self.analytics = FakeAnalyticsRepository()
        self.outbox = FakeOutboxRepository()
        self.idempotency = FakeIdempotencyRepository()
        self.commits = 0
        self.fail_next_commit_with_conflict = False

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        return None

    async def commit(self) -> None:
        if self.fail_next_commit_with_conflict:
            self.fail_next_commit_with_conflict = False
            raise VersionConflictError()
        self.commits += 1

    async def rollback(self) -> None:
        return None
