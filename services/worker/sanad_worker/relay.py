"""Outbox relay: moves committed events from Postgres to RabbitMQ.

`FOR UPDATE SKIP LOCKED` lets several worker replicas poll the same table safely: each
replica locks a different batch of rows, and none of them wait on each other.
"""

import asyncio
import json
from datetime import UTC, datetime

import aio_pika
import structlog
from aio_pika.abc import AbstractExchange
from app.models import OutboxMessage
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from sanad_worker.metrics import OUTBOX_LAG_SECONDS, OUTBOX_PUBLISH_FAILURES, OUTBOX_PUBLISHED

log = structlog.get_logger(__name__)


class OutboxRelay:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        exchange: AbstractExchange,
        batch_size: int = 100,
        poll_seconds: float = 1.0,
    ) -> None:
        self.session_factory = session_factory
        self.exchange = exchange
        self.batch_size = batch_size
        self.poll_seconds = poll_seconds

    async def run_once(self) -> int:
        """Publish one batch. Returns how many messages were published."""
        async with self.session_factory() as session, session.begin():
            stmt = (
                select(OutboxMessage)
                .where(OutboxMessage.published_at.is_(None))
                .order_by(OutboxMessage.created_at)
                .limit(self.batch_size)
                .with_for_update(skip_locked=True)
            )
            batch = list((await session.scalars(stmt)).all())
            published = 0
            for msg in batch:
                try:
                    await self.exchange.publish(
                        aio_pika.Message(
                            body=json.dumps(msg.payload).encode(),
                            message_id=str(msg.id),  # consumers dedupe on this
                            content_type="application/json",
                            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                            timestamp=msg.created_at,
                            type=msg.event_type,
                        ),
                        routing_key=msg.event_type,
                    )
                    # Publisher confirms are on (aio-pika default), so this line runs
                    # only after the broker has accepted the message.
                    msg.published_at = datetime.now(UTC)
                    published += 1
                    OUTBOX_PUBLISHED.inc()
                except Exception:
                    msg.attempts += 1
                    OUTBOX_PUBLISH_FAILURES.inc()
                    log.exception("outbox_publish_failed", message_id=str(msg.id))
                    break  # keep per-aggregate order: stop this batch, retry next poll
            # Commit marks published rows. If we crash before commit, they're re-sent:
            # at-least-once delivery, which is why consumers must be idempotent.
        if published:
            log.info("outbox_published", count=published)
        await self._record_lag()
        return published

    async def _record_lag(self) -> None:
        async with self.session_factory() as session:
            oldest = await session.scalar(
                select(func.min(OutboxMessage.created_at)).where(
                    OutboxMessage.published_at.is_(None)
                )
            )
        OUTBOX_LAG_SECONDS.set((datetime.now(UTC) - oldest).total_seconds() if oldest else 0)

    async def run(self, stop: asyncio.Event) -> None:
        log.info("relay_started")
        while not stop.is_set():
            try:
                sent = await self.run_once()
            except Exception:
                log.exception("relay_iteration_failed")
                sent = 0
            if sent < self.batch_size:  # caught up → sleep; otherwise drain immediately
                try:
                    await asyncio.wait_for(stop.wait(), timeout=self.poll_seconds)
                except TimeoutError:
                    pass
