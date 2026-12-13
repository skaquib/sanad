"""Periodic job: flag open requests that passed their SLA deadline and emit an event.

Uses a set-based UPDATE ... RETURNING (one statement, any number of rows) instead of
loading rows into Python. The outbox rows are written in the same transaction.
"""

import asyncio
import uuid
from datetime import UTC, datetime

import structlog
from app.domain.enums import OPEN_STATUSES
from app.models import OutboxMessage, ServiceRequest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from sanad_worker.metrics import SLA_BREACHES

log = structlog.get_logger(__name__)


class SlaMonitor:
    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession], interval_seconds: float = 60.0
    ) -> None:
        self.session_factory = session_factory
        self.interval_seconds = interval_seconds

    async def run_once(self) -> int:
        now = datetime.now(UTC)
        sr = ServiceRequest
        async with self.session_factory() as session, session.begin():
            # Core UPDATE (not ORM): it doesn't bump `version`, so agents editing a request
            # don't get a 409 just because the system flagged a breach.
            stmt = (
                update(sr)
                .where(
                    sr.status.in_(OPEN_STATUSES),
                    sr.sla_breached.is_(False),
                    sr.sla_due_at < now,
                )
                .values(sla_breached=True)
                .returning(sr.id, sr.tenant_id, sr.reference, sr.status, sr.priority)
                .execution_options(synchronize_session=False)
            )
            rows = (await session.execute(stmt)).all()
            for row in rows:
                session.add(
                    OutboxMessage(
                        id=uuid.uuid4(),
                        aggregate_type="service_request",
                        aggregate_id=str(row.id),
                        event_type="request.sla_breached",
                        payload={
                            "event_type": "request.sla_breached",
                            "tenant_id": row.tenant_id,
                            "request_id": str(row.id),
                            "reference": row.reference,
                            "status": row.status,
                            "priority": row.priority,
                            "occurred_at": now.isoformat(),
                        },
                        attempts=0,
                        created_at=now,
                    )
                )
        if rows:
            SLA_BREACHES.inc(len(rows))
            log.warning("sla_breaches_detected", count=len(rows))
        return len(rows)

    async def run(self, stop: asyncio.Event) -> None:
        log.info("sla_monitor_started", interval=self.interval_seconds)
        while not stop.is_set():
            try:
                await self.run_once()
            except Exception:
                log.exception("sla_monitor_failed")
            try:
                await asyncio.wait_for(stop.wait(), timeout=self.interval_seconds)
            except TimeoutError:
                pass
