"""Cache-aside helper.

Read path:  look in cache → hit? return it → miss? load from DB, store with a TTL, return.
We use short TTLs (seconds) for dashboard KPIs: slightly stale numbers are fine, and
it removes heavy GROUP BY queries when 200 managers open the dashboard at 9am.
"""

import json
import time
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

import structlog
from redis.asyncio import Redis
from redis.exceptions import RedisError

log = structlog.get_logger(__name__)


class Cache(Protocol):
    async def get(self, key: str) -> Any | None: ...
    async def set(self, key: str, value: Any, ttl_seconds: int) -> None: ...


class RedisCache:
    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    async def get(self, key: str) -> Any | None:
        try:
            raw = await self.redis.get(key)
        except RedisError:
            log.warning("cache_get_failed", key=key)  # cache down ≠ API down: fall through to DB
            return None
        return json.loads(raw) if raw else None

    async def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        try:
            await self.redis.set(key, json.dumps(value, default=str), ex=ttl_seconds)
        except RedisError:
            log.warning("cache_set_failed", key=key)


class InMemoryCache:
    def __init__(self) -> None:
        self._data: dict[str, tuple[float, Any]] = {}

    async def get(self, key: str) -> Any | None:
        item = self._data.get(key)
        if not item or item[0] < time.monotonic():
            return None
        return item[1]

    async def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        self._data[key] = (time.monotonic() + ttl_seconds, value)


async def cached(
    cache: Cache, key: str, ttl_seconds: int, loader: Callable[[], Awaitable[Any]]
) -> Any:
    if ttl_seconds > 0 and (hit := await cache.get(key)) is not None:
        return hit
    value = await loader()
    if ttl_seconds > 0:
        await cache.set(key, value, ttl_seconds)
    return value
