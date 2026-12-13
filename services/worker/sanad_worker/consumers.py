"""Event consumers. RabbitMQ delivers at-least-once, so each consumer is idempotent:
it records (message_id, consumer) in `processed_messages` in the same transaction as its
side effects. A redelivered duplicate finds the row and is acknowledged without re-running.
"""

import json
import uuid
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

import structlog
from aio_pika.abc import AbstractIncomingMessage
from app.core.live import live_channel
from app.models import ProcessedMessage
from redis.asyncio import Redis
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from sanad_worker.metrics import MESSAGES_PROCESSED

log = structlog.get_logger(__name__)

Handler = Callable[[dict[str, Any]], Awaitable[None]]


class DedupeStore(Protocol):
    async def mark_processed(self, message_id: uuid.UUID, consumer: str) -> bool:
        """True if this is the first time; False if already processed."""
        ...


class SqlDedupeStore:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def mark_processed(self, message_id: uuid.UUID, consumer: str) -> bool:
        stmt = (
            insert(ProcessedMessage)
            .values(message_id=message_id, consumer=consumer)
            .on_conflict_do_nothing()
            .returning(ProcessedMessage.message_id)
        )
        return (await self.session.scalar(stmt)) is not None


async def process_once(
    store: DedupeStore,
    message_id: uuid.UUID,
    consumer: str,
    payload: dict[str, Any],
    handler: Handler,
) -> bool:
    """Run handler only for the first delivery. Returns True if the handler ran."""
    if not await store.mark_processed(message_id, consumer):
        log.info("duplicate_message_skipped", message_id=str(message_id), consumer=consumer)
        return False
    await handler(payload)
    return True


def to_live_event(payload: dict[str, Any]) -> dict[str, Any]:
    """Only the fields the browser needs: never forward internal payload fields."""
    return {
        "event_type": payload["event_type"],
        "request_id": payload["request_id"],
        "reference": payload["reference"],
        "status": payload["status"],
        "occurred_at": payload["occurred_at"],
    }


def live_updates_handler(redis: Redis) -> Handler:
    async def handle(payload: dict[str, Any]) -> None:
        await redis.publish(live_channel(payload["tenant_id"]), json.dumps(to_live_event(payload)))

    return handle


async def notifications_handler(payload: dict[str, Any]) -> None:
    # Production: call the customer's SMTP/SMS gateway (configured per tenant).
    log.info(
        "notification_sent",
        event_type=payload["event_type"],
        reference=payload["reference"],
        channel="email",
    )


def make_consumer(
    name: str,
    session_factory: async_sessionmaker[AsyncSession],
    handler: Handler,
) -> Callable[[AbstractIncomingMessage], Awaitable[None]]:
    async def on_message(message: AbstractIncomingMessage) -> None:
        # requeue=False: if the handler raises, the broker dead-letters the message to
        # sanad.dlq instead of redelivering it forever (a "poison message" loop).
        async with message.process(requeue=False):
            structlog.contextvars.bind_contextvars(message_id=message.message_id, consumer=name)
            payload = json.loads(message.body)
            try:
                async with session_factory() as session, session.begin():
                    ran = await process_once(
                        SqlDedupeStore(session),
                        uuid.UUID(str(message.message_id)),
                        name,
                        payload,
                        handler,
                    )
            except Exception:
                MESSAGES_PROCESSED.labels(name, "failed").inc()
                log.exception("message_failed_dead_lettered")
                raise  # message.process() rejects it → dead-letter queue
            MESSAGES_PROCESSED.labels(name, "ok" if ran else "duplicate").inc()

    return on_message
