import os
from datetime import UTC, datetime

import pytest

# Tests never read a developer's local .env, and never need a real IdP.
os.environ.setdefault("SANAD_ENVIRONMENT", "test")
os.environ.setdefault("SANAD_AUTH_MODE", "dev")
os.environ.setdefault("SANAD_LOG_JSON", "false")
os.environ.setdefault("SANAD_RATE_LIMIT_BACKEND", "memory")

from app.core.security import Principal
from app.domain.enums import Role
from tests.fakes import FakeUnitOfWork

FIXED_NOW = datetime(2026, 12, 13, 9, 0, tzinfo=UTC)


class FakeClock:
    def __init__(self, now: datetime = FIXED_NOW) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


def make_principal(*roles: Role, tenant: str = "acme", subject: str = "u-1") -> Principal:
    return Principal(
        subject=subject, username=f"user-{subject}", tenant_id=tenant, roles=frozenset(roles)
    )


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def uow() -> FakeUnitOfWork:
    return FakeUnitOfWork()


@pytest.fixture
def agent() -> Principal:
    return make_principal(Role.AGENT)


@pytest.fixture
def requester() -> Principal:
    return make_principal(Role.REQUESTER, subject="u-2")
