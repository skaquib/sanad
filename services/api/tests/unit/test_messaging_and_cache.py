import pytest

from app.core.cache import InMemoryCache, cached
from app.core.errors import IdempotencyKeyReuseError
from app.domain.enums import Category, Priority, Status
from app.schemas.requests import ServiceRequestCreate, TransitionRequest
from app.services.analytics import AnalyticsService
from app.services.requests import RequestService

BODY = ServiceRequestCreate(
    title="Water leak near Al Wahda",
    category=Category.MAINTENANCE,
    priority=Priority.CRITICAL,
    requester_name="Saeed",
    requester_email="saeed@example.ae",
)


@pytest.fixture
def service(uow, clock) -> RequestService:
    return RequestService(uow, clock)


async def test_every_change_writes_an_outbox_message(service, uow, requester, agent):
    req = await service.create(requester, BODY)
    await service.transition(agent, req.id, TransitionRequest(to_status=Status.ASSIGNED, version=1))

    types = [m.event_type for m in uow.outbox.rows]
    assert types == ["request.created", "request.status_changed"]
    assert uow.outbox.rows[-1].payload["status"] == "assigned"
    assert uow.outbox.rows[-1].payload["tenant_id"] == "acme"


async def test_same_idempotency_key_returns_same_response(service, uow, requester):
    first, replayed1 = await service.create_idempotent(requester, BODY, "key-123")
    second, replayed2 = await service.create_idempotent(requester, BODY, "key-123")

    assert (replayed1, replayed2) == (False, True)
    assert first == second
    assert len(uow.requests.rows) == 1  # retry did NOT create a duplicate


async def test_same_key_with_different_body_is_rejected(service, requester):
    await service.create_idempotent(requester, BODY, "key-123")
    changed = BODY.model_copy(update={"title": "Something else entirely"})
    with pytest.raises(IdempotencyKeyReuseError):
        await service.create_idempotent(requester, changed, "key-123")


async def test_idempotency_keys_are_scoped_per_tenant(service, uow, requester):
    from tests.conftest import make_principal

    other_tenant = make_principal(*requester.roles, tenant="other-co")
    await service.create_idempotent(requester, BODY, "same-key")
    _, replayed = await service.create_idempotent(other_tenant, BODY, "same-key")
    assert replayed is False


async def test_cache_aside_calls_loader_once_within_ttl():
    cache, calls = InMemoryCache(), 0

    async def loader() -> dict[str, int]:
        nonlocal calls
        calls += 1
        return {"n": calls}

    assert await cached(cache, "k", 30, loader) == {"n": 1}
    assert await cached(cache, "k", 30, loader) == {"n": 1}
    assert calls == 1


async def test_summary_is_cached_per_tenant(uow, agent):
    from tests.conftest import make_principal

    analytics = AnalyticsService(uow, summary_ttl=30)
    a = await analytics.summary(agent)
    uow.analytics._summary = {**uow.analytics._summary, "total_open": 99}
    b = await analytics.summary(agent)
    other = await analytics.summary(make_principal(*agent.roles, tenant="other-co"))

    assert a.total_open == b.total_open == 0  # served from cache
    assert other.total_open == 99  # different tenant → different key → fresh load
