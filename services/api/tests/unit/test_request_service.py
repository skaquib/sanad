from datetime import timedelta

import pytest

from app.core.errors import ForbiddenError, NotFoundError, VersionConflictError
from app.domain.enums import Category, Priority, Status
from app.schemas.requests import (
    RequestFilters,
    ServiceRequestCreate,
    ServiceRequestUpdate,
    TransitionRequest,
)
from app.services.requests import RequestService
from tests.conftest import make_principal


def _payload(**overrides: object) -> ServiceRequestCreate:
    data = {
        "title": "Streetlight broken on Corniche Rd",
        "category": Category.MAINTENANCE,
        "priority": Priority.HIGH,
        "requester_name": "Fatima",
        "requester_email": "fatima@example.ae",
    }
    data.update(overrides)
    return ServiceRequestCreate.model_validate(data)


@pytest.fixture
def service(uow, clock) -> RequestService:
    return RequestService(uow, clock)


async def test_create_sets_reference_sla_and_audit_event(service, uow, clock, requester):
    req = await service.create(requester, _payload())

    assert req.reference == "SR-2026-000001"
    assert req.status == Status.NEW
    assert req.tenant_id == "acme"
    assert req.sla_due_at == clock.now + timedelta(hours=24)
    assert req.version == 1
    assert [e.event_type for e in uow.events.rows] == ["request.created"]
    assert uow.commits == 1


async def test_tenant_isolation_returns_404_for_other_tenant(service, requester):
    req = await service.create(requester, _payload())
    outsider = make_principal(*requester.roles, tenant="other-co")

    with pytest.raises(NotFoundError):
        await service.get(outsider, req.id)


async def test_requester_cannot_transition(service, requester):
    req = await service.create(requester, _payload())
    with pytest.raises(ForbiddenError):
        await service.transition(
            requester, req.id, TransitionRequest(to_status=Status.ASSIGNED, version=1)
        )


async def test_assign_defaults_assignee_to_caller(service, requester, agent):
    req = await service.create(requester, _payload())
    updated = await service.transition(
        agent, req.id, TransitionRequest(to_status=Status.ASSIGNED, version=1)
    )
    assert updated.assignee_id == agent.subject
    assert updated.version == 2


async def test_stale_version_is_rejected(service, requester, agent):
    req = await service.create(requester, _payload())
    await service.update(agent, req.id, ServiceRequestUpdate(version=1, team="roads"))

    with pytest.raises(VersionConflictError):
        await service.update(agent, req.id, ServiceRequestUpdate(version=1, team="parks"))


async def test_priority_change_recomputes_sla(service, requester, agent, clock):
    req = await service.create(requester, _payload(priority=Priority.LOW))
    updated = await service.update(
        agent, req.id, ServiceRequestUpdate(version=1, priority=Priority.CRITICAL)
    )
    assert updated.sla_due_at == req.created_at + timedelta(hours=4)


async def test_resolve_then_reopen_clears_resolved_at(service, requester, agent, clock):
    req = await service.create(requester, _payload())
    for v, to in enumerate([Status.ASSIGNED, Status.IN_PROGRESS, Status.RESOLVED], start=1):
        req = await service.transition(agent, req.id, TransitionRequest(to_status=to, version=v))
    assert req.resolved_at == clock.now

    req = await service.transition(
        agent, req.id, TransitionRequest(to_status=Status.IN_PROGRESS, version=4)
    )
    assert req.resolved_at is None


async def test_cursor_pagination_walks_all_rows_without_duplicates(service, requester, clock):
    for i in range(5):
        clock.now += timedelta(minutes=1)
        await service.create(requester, _payload(title=f"Request number {i}"))

    seen, cursor = [], None
    while True:
        items, cursor = await service.search(requester, RequestFilters(), 2, cursor)
        seen.extend(r.title for r in items)
        if cursor is None:
            break
    assert seen == [f"Request number {i}" for i in reversed(range(5))]
