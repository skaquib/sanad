"""HTTP-level tests: the real FastAPI app (routing, validation, error handlers, middleware)
with the database swapped for in-memory fakes. Fast, and no Docker needed."""

from collections.abc import AsyncIterator

import httpx
import pytest

from app.api import deps
from app.core.cache import InMemoryCache
from app.core.config import Settings
from app.core.rate_limit import InMemoryRateLimiter
from app.core.security import Principal
from app.domain.enums import Role
from app.main import create_app
from tests.conftest import make_principal
from tests.fakes import FakeUnitOfWork


class Harness:
    def __init__(self) -> None:
        self.uow = FakeUnitOfWork()
        self.principal: Principal = make_principal(Role.AGENT, Role.REQUESTER)
        self.settings = Settings(environment="test", auth_mode="oidc", rate_limit_per_minute=1000)
        self.app = create_app(self.settings)
        # ASGITransport doesn't run the lifespan, so set the shared state it would create.
        self.app.state.rate_limiter = InMemoryRateLimiter()
        self.app.state.cache = InMemoryCache()

        async def fake_uow() -> AsyncIterator[FakeUnitOfWork]:
            yield self.uow

        async def fake_principal() -> Principal:
            return self.principal

        self.app.dependency_overrides[deps.get_uow] = fake_uow
        self.app.dependency_overrides[deps.get_principal] = fake_principal
        self.app.dependency_overrides[deps.get_settings] = lambda: self.settings


@pytest.fixture
def harness() -> Harness:
    return Harness()


@pytest.fixture
async def client(harness: Harness) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=harness.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
