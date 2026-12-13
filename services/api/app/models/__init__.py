"""Import every model here so Alembic autogenerate sees the full metadata."""

from app.models.messaging import IdempotencyKey, OutboxMessage, ProcessedMessage
from app.models.request_event import RequestEvent
from app.models.service_request import ServiceRequest

__all__ = ["IdempotencyKey", "OutboxMessage", "ProcessedMessage", "RequestEvent", "ServiceRequest"]
