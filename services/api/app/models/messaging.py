"""Tables that make messaging reliable: outbox, consumer dedupe, API idempotency keys."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Index, Integer, String, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, JSONType, TZDateTime, utcnow


class OutboxMessage(Base):
    """Event waiting to be published. Written in the SAME transaction as the business change."""

    __tablename__ = "outbox_messages"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    aggregate_type: Mapped[str] = mapped_column(String(64), nullable=False)
    aggregate_id: Mapped[str] = mapped_column(String(64), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(TZDateTime, nullable=False, default=utcnow)
    published_at: Mapped[datetime | None] = mapped_column(TZDateTime)

    __table_args__ = (
        # Partial index: only unpublished rows. Stays tiny even with millions of published rows.
        Index(
            "ix_outbox_unpublished",
            "created_at",
            postgresql_where=text("published_at IS NULL"),
        ),
    )


class ProcessedMessage(Base):
    """Consumer-side dedupe: (message_id, consumer) processed once, even if delivered twice."""

    __tablename__ = "processed_messages"

    message_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    consumer: Mapped[str] = mapped_column(String(64), primary_key=True)
    processed_at: Mapped[datetime] = mapped_column(TZDateTime, nullable=False, default=utcnow)


class IdempotencyKey(Base):
    """API-side dedupe: a retried POST with the same Idempotency-Key returns the first response."""

    __tablename__ = "idempotency_keys"

    tenant_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    response_body: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)
    created_at: Mapped[datetime] = mapped_column(TZDateTime, nullable=False, default=utcnow)
