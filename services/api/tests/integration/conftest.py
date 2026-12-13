"""Integration tests against a REAL PostgreSQL started by Testcontainers.

Run:  uv run pytest -m integration      (needs Docker running)
Each test session gets a throwaway Postgres; migrations run exactly as in production.
"""

import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

API_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def postgres_url() -> Iterator[str]:
    from testcontainers.postgres import PostgresContainer

    with PostgresContainer("postgres:16-alpine", driver="asyncpg") as pg:
        url = pg.get_connection_url()
        os.environ["SANAD_DATABASE_URL"] = url
        from app.core.config import get_settings

        get_settings.cache_clear()
        cfg = Config(str(API_ROOT / "alembic.ini"))
        cfg.set_main_option("script_location", str(API_ROOT / "migrations"))
        command.upgrade(cfg, "head")  # same migrations as production
        yield url


@pytest.fixture
async def session_factory(postgres_url: str) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(postgres_url)
    yield async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as conn:  # clean slate between tests
        await conn.execute(
            text(
                "TRUNCATE service_requests, request_events, outbox_messages, "
                "idempotency_keys, processed_messages CASCADE"
            )
        )
    await engine.dispose()
