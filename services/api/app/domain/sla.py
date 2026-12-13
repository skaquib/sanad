"""SLA policy: how long each priority has to be resolved."""

from datetime import datetime, timedelta

from app.domain.enums import OPEN_STATUSES, Priority, Status

SLA_HOURS: dict[Priority, int] = {
    Priority.CRITICAL: 4,
    Priority.HIGH: 24,
    Priority.MEDIUM: 72,
    Priority.LOW: 120,
}

AT_RISK_WINDOW = timedelta(hours=4)


def compute_due_at(priority: Priority, created_at: datetime) -> datetime:
    return created_at + timedelta(hours=SLA_HOURS[priority])


def is_breached(status: Status, due_at: datetime, now: datetime) -> bool:
    """Only open requests can breach. A resolved request is judged by resolved_at instead."""
    return status in OPEN_STATUSES and now > due_at


def is_at_risk(status: Status, due_at: datetime, now: datetime) -> bool:
    return status in OPEN_STATUSES and now <= due_at <= now + AT_RISK_WINDOW
