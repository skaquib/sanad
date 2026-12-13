import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import structlog

from app.core.errors import NotFoundError, VersionConflictError
from app.core.security import Principal
from app.domain.enums import Role, Status
from app.domain.sla import compute_due_at
from app.domain.state_machine import ensure_transition
from app.models import RequestEvent, ServiceRequest
from app.repositories.interfaces import UnitOfWork
from app.schemas.requests import (
    RequestFilters,
    ServiceRequestCreate,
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
        await self.uow.commit()
        log.info("request_created", request_id=str(request.id), reference=request.reference)
        return request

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
        await self.uow.commit()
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
