from datetime import UTC, datetime, timedelta

import pytest

from app.core.errors import InvalidTransitionError
from app.domain.enums import Priority, Status
from app.domain.sla import compute_due_at, is_at_risk, is_breached
from app.domain.state_machine import ALLOWED_TRANSITIONS, can_transition, ensure_transition

NOW = datetime(2026, 12, 13, 9, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("priority", "hours"),
    [(Priority.CRITICAL, 4), (Priority.HIGH, 24), (Priority.MEDIUM, 72), (Priority.LOW, 120)],
)
def test_sla_due_at_per_priority(priority: Priority, hours: int) -> None:
    assert compute_due_at(priority, NOW) == NOW + timedelta(hours=hours)


def test_open_request_past_due_is_breached() -> None:
    assert is_breached(Status.IN_PROGRESS, NOW - timedelta(minutes=1), NOW)


def test_resolved_request_is_never_breached_by_open_rule() -> None:
    assert not is_breached(Status.RESOLVED, NOW - timedelta(days=1), NOW)


def test_at_risk_window() -> None:
    assert is_at_risk(Status.NEW, NOW + timedelta(hours=3), NOW)
    assert not is_at_risk(Status.NEW, NOW + timedelta(hours=5), NOW)


def test_every_status_has_a_transition_entry() -> None:
    assert set(ALLOWED_TRANSITIONS) == set(Status)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (Status.NEW, Status.ASSIGNED),
        (Status.ASSIGNED, Status.IN_PROGRESS),
        (Status.IN_PROGRESS, Status.RESOLVED),
        (Status.RESOLVED, Status.IN_PROGRESS),  # reopen
        (Status.RESOLVED, Status.CLOSED),
    ],
)
def test_allowed_transitions(current: Status, target: Status) -> None:
    assert can_transition(current, target)


@pytest.mark.parametrize(
    ("current", "target"),
    [
        (Status.NEW, Status.RESOLVED),  # can't skip work
        (Status.CLOSED, Status.IN_PROGRESS),  # terminal
        (Status.CANCELLED, Status.NEW),  # terminal
    ],
)
def test_forbidden_transitions_raise(current: Status, target: Status) -> None:
    with pytest.raises(InvalidTransitionError):
        ensure_transition(current, target)
