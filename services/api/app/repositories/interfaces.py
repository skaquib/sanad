"""Ports (interfaces). Services depend on these Protocols, not on SQLAlchemy.

Production uses the SQLAlchemy implementations; unit tests plug in fast in-memory fakes.
This is the Dependency Inversion principle (the "D" in SOLID), and it's why our service
tests run in milliseconds without a database.
"""

import uuid
from datetime import datetime
from types import TracebackType
from typing import Any, Protocol, Self

from app.models import IdempotencyKey, OutboxMessage, RequestEvent, ServiceRequest
from app.schemas.requests import RequestFilters


class RequestRepository(Protocol):
    async def next_reference(self, year: int) -> str: ...
    async def add(self, request: ServiceRequest) -> None: ...
    async def get(self, tenant_id: str, request_id: uuid.UUID) -> ServiceRequest | None: ...
    async def list(
        self, tenant_id: str, filters: RequestFilters, limit: int, cursor: str | None
    ) -> tuple[list[ServiceRequest], str | None]: ...


class EventRepository(Protocol):
    async def add(self, event: RequestEvent) -> None: ...
    async def list_for_request(
        self, tenant_id: str, request_id: uuid.UUID
    ) -> list[RequestEvent]: ...


class AnalyticsRepository(Protocol):
    async def summary(self, tenant_id: str, now: datetime) -> dict[str, Any]: ...
    async def trend(self, tenant_id: str, days: int, now: datetime) -> list[dict[str, Any]]: ...


class OutboxRepository(Protocol):
    async def add(self, message: OutboxMessage) -> None: ...


class IdempotencyRepository(Protocol):
    async def get(self, tenant_id: str, key: str) -> IdempotencyKey | None: ...
    async def add(self, record: IdempotencyKey) -> None: ...


class UnitOfWork(Protocol):
    """One business operation = one transaction. Commit all or nothing."""

    requests: RequestRepository
    events: EventRepository
    analytics: AnalyticsRepository
    outbox: OutboxRepository
    idempotency: IdempotencyRepository

    async def __aenter__(self) -> Self: ...
    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...
    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
