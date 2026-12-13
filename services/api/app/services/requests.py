import hashlib
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import structlog

from app.core.errors import IdempotencyKeyReuseError, NotFoundError, VersionConflictError
from app.core.metrics import REQUESTS_CREATED, STATUS_TRANSITIONS
from app.core.security import Principal
from app.domain.enums import Role, Status
from app.domain.sla import compute_due_at
from app.domain.state_machine import ensure_transition
from app.models import IdempotencyKey, OutboxMessage, RequestEvent, ServiceRequest
from app.repositories.interfaces import UnitOfWork
from app.schemas.requests import (
    RequestFilters,
    ServiceRequestCreate,
    ServiceRequestOut,
    ServiceRequestUpdate,
    TransitionRequest,
)

log = structlog.get_logger(__name__)

Clock = Callable[[], datetime]


def utc_clock() -> datetime:
    return datetime.now(UTC)


class RequestService:
    def __init__(self, uow: UnitOfWork, clock: Clock = utc_clock) -> None:
        self.uow = uow
        self.clock = clock

    # ---------- commands (change state) ----------

    async def create(self, principal: Principal, data: ServiceRequestCreate) -> ServiceRequest:
        request = await self._stage_create(principal, data)
        await self.uow.commit()
        REQUESTS_CREATED.labels(request.priority).inc()
        log.info("request_created", request_id=str(request.id), reference=request.reference)
        return request

    async def create_idempotent(
        self, principal: Principal, data: ServiceRequestCreate, key: str | None
    ) -> tuple[dict[str, Any], bool]:
        """Returns (response_body, replayed). Safe for clients to retry on timeouts."""
        if key is None:
            request = await self.create(principal, data)
            return ServiceRequestOut.model_validate(request).model_dump(mode="json"), False

        request_hash = hashlib.sha256(data.model_dump_json().encode()).hexdigest()
        existing = await self.uow.idempotency.get(principal.tenant_id, key)
        if existing is not None:
            if existing.request_hash != request_hash:
                raise IdempotencyKeyReuseError()
            log.info("idempotent_replay", key=key)
            return existing.response_body, True

        request = await self._stage_create(principal, data)
        body = ServiceRequestOut.model_validate(request).model_dump(mode="json")
        await self.uow.idempotency.add(
            IdempotencyKey(
                tenant_id=principal.tenant_id,
                key=key,
                request_hash=request_hash,
                status_code=201,
                response_body=body,
                created_at=self.clock(),
            )
        )
        await self.uow.commit()  # request + audit event + outbox + idempotency key: one commit
        REQUESTS_CREATED.labels(request.priority).inc()
        return body, False

    async def update(
        self, principal: Principal, request_id: uuid.UUID, data: ServiceRequestUpdate
    ) -> ServiceRequest:
        principal.require(Role.AGENT, Role.MANAGER)
        request = await self._get_or_404(principal, request_id)
        self._check_version(request, data.version)

        now = self.clock()
        changes = data.model_dump(exclude_unset=True, exclude={"version"})
        for field, value in changes.items():
            setattr(request, field, value)
        if "priority" in changes:
            request.sla_due_at = compute_due_at(request.priority, request.created_at)
        request.version += 1
        request.updated_at = now

        await self._record(request, principal, "request.updated", {"fields": sorted(changes)}, now)
        await self._publish(request, "request.updated", now)
        await self.uow.commit()
        return request

    async def transition(
        self, principal: Principal, request_id: uuid.UUID, data: TransitionRequest
    ) -> ServiceRequest:
        principal.require(Role.AGENT, Role.MANAGER)
        request = await self._get_or_404(principal, request_id)
        self._check_version(request, data.version)
        ensure_transition(request.status, data.to_status)

        now = self.clock()
        previous = request.status
        request.status = data.to_status
        if data.to_status == Status.ASSIGNED and request.assignee_id is None:
            request.assignee_id = principal.subject
        if data.to_status == Status.RESOLVED:
            request.resolved_at = now
        if previous == Status.RESOLVED and data.to_status == Status.IN_PROGRESS:
            request.resolved_at = None  # reopened
        request.version += 1
        request.updated_at = now

        await self._record(
            request,
            principal,
            "request.status_changed",
            {"from": previous, "to": data.to_status, "note": data.note},
            now,
        )
        await self._publish(request, "request.status_changed", now)
        await self.uow.commit()
        STATUS_TRANSITIONS.labels(data.to_status).inc()
        log.info(
            "request_transitioned", request_id=str(request.id), frm=previous, to=data.to_status
        )
        return request

    # ---------- queries (read state) ----------

    async def get(self, principal: Principal, request_id: uuid.UUID) -> ServiceRequest:
        return await self._get_or_404(principal, request_id)

    async def search(
        self, principal: Principal, filters: RequestFilters, limit: int, cursor: str | None
    ) -> tuple[list[ServiceRequest], str | None]:
        return await self.uow.requests.list(principal.tenant_id, filters, limit, cursor)

    async def list_events(self, principal: Principal, request_id: uuid.UUID) -> list[RequestEvent]:
        await self._get_or_404(principal, request_id)
        return await self.uow.events.list_for_request(principal.tenant_id, request_id)

    # ---------- helpers ----------

    async def _stage_create(
        self, principal: Principal, data: ServiceRequestCreate
    ) -> ServiceRequest:
        """Build and stage a new request (no commit), so callers can add more to the same tx."""
        principal.require(Role.REQUESTER, Role.AGENT, Role.MANAGER)
        now = self.clock()
        request = ServiceRequest(
            id=uuid.uuid4(),
            tenant_id=principal.tenant_id,
            reference=await self.uow.requests.next_reference(now.year),
            title=data.title,
            description=data.description,
            category=data.category,
            priority=data.priority,
            status=Status.NEW,
            requester_name=data.requester_name,
            requester_email=str(data.requester_email),
            team=data.team,
            sla_due_at=compute_due_at(data.priority, now),
            sla_breached=False,
            version=1,
            created_at=now,
            updated_at=now,
        )
        await self.uow.requests.add(request)
        await self._record(
            request,
            principal,
            "request.created",
            {"priority": request.priority, "category": request.category},
            now,
        )
        await self._publish(request, "request.created", now)
        return request

    async def _get_or_404(self, principal: Principal, request_id: uuid.UUID) -> ServiceRequest:
        request = await self.uow.requests.get(principal.tenant_id, request_id)
        if request is None:
            # Same 404 for "doesn't exist" and "belongs to another tenant": no data leak.
            raise NotFoundError(f"Request {request_id} not found")
        return request

    @staticmethod
    def _check_version(request: ServiceRequest, expected: int) -> None:
        if request.version != expected:
            raise VersionConflictError(
                f"Request is at version {request.version}, you sent {expected}. Reload and retry."
            )

    async def _record(
        self,
        request: ServiceRequest,
        principal: Principal,
        event_type: str,
        payload: dict[str, Any],
        now: datetime,
    ) -> None:
        """Audit trail row (who did what)."""
        await self.uow.events.add(
            RequestEvent(
                id=uuid.uuid4(),
                request_id=request.id,
                tenant_id=request.tenant_id,
                event_type=event_type,
                actor=principal.username,
                payload=payload,  # StrEnum values serialize to JSON as plain strings
                created_at=now,
            )
        )

    async def _publish(self, request: ServiceRequest, event_type: str, now: datetime) -> None:
        """Integration event for other services, via the transactional outbox (ADR-0004)."""
        await self.uow.outbox.add(
            OutboxMessage(
                id=uuid.uuid4(),
                aggregate_type="service_request",
                aggregate_id=str(request.id),
                event_type=event_type,
                payload={
                    "event_type": event_type,
                    "tenant_id": request.tenant_id,
                    "request_id": str(request.id),
                    "reference": request.reference,
                    "status": request.status,
                    "priority": request.priority,
                    "occurred_at": now.isoformat(),
                },
                attempts=0,
                created_at=now,
            )
        )
