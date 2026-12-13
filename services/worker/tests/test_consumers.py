import uuid
from typing import Any

from sanad_worker.consumers import process_once, to_live_event
from sanad_worker.topology import LIVE_UPDATES, NOTIFICATIONS


class FakeStore:
    def __init__(self) -> None:
        self.seen: set[tuple[uuid.UUID, str]] = set()

    async def mark_processed(self, message_id: uuid.UUID, consumer: str) -> bool:
        key = (message_id, consumer)
        if key in self.seen:
            return False
        self.seen.add(key)
        return True


PAYLOAD = {
    "event_type": "request.created",
    "tenant_id": "acme",
    "request_id": str(uuid.uuid4()),
    "reference": "SR-2026-000001",
    "status": "new",
    "priority": "high",
    "occurred_at": "2026-12-13T09:00:00+00:00",
}


async def test_duplicate_delivery_runs_handler_once():
    store, calls = FakeStore(), []

    async def handler(p: dict[str, Any]) -> None:
        calls.append(p)

    msg_id = uuid.uuid4()
    assert await process_once(store, msg_id, "live-updates", PAYLOAD, handler) is True
    assert await process_once(store, msg_id, "live-updates", PAYLOAD, handler) is False
    assert len(calls) == 1


async def test_same_message_is_processed_once_per_consumer():
    store = FakeStore()

    async def noop(p: dict[str, Any]) -> None:
        return None

    msg_id = uuid.uuid4()
    assert await process_once(store, msg_id, "live-updates", PAYLOAD, noop)
    assert await process_once(store, msg_id, "notifications", PAYLOAD, noop)


def test_live_event_does_not_leak_internal_fields():
    event = to_live_event(PAYLOAD)
    assert "tenant_id" not in event
    assert set(event) == {"event_type", "request_id", "reference", "status", "occurred_at"}


def test_bindings_route_breaches_to_notifications():
    assert "request.sla_breached" in NOTIFICATIONS.bindings
    assert LIVE_UPDATES.bindings == ("request.#",)
