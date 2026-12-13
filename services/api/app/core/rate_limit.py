"""Per-user rate limiting (fixed one-minute window).

Protects the API from a runaway script or abusive client. The limiter is an interface:
in-memory for local/tests, Redis in real deployments (shared across all API replicas).
"""

import time
from typing import Protocol

from redis.asyncio import Redis
from redis.exceptions import RedisError


class RateLimiter(Protocol):
    async def hit(self, key: str, limit: int, window_seconds: int = 60) -> tuple[bool, int]:
        """Record one request. Returns (allowed, seconds_until_window_resets)."""
        ...


class InMemoryRateLimiter:
    """Single-process only. Fine for local dev and tests, wrong for multiple replicas."""

    def __init__(self) -> None:
        self._counts: dict[str, int] = {}
        self._window = -1

    async def hit(self, key: str, limit: int, window_seconds: int = 60) -> tuple[bool, int]:
        now = int(time.time())
        window = now // window_seconds
        if window != self._window:  # new window: forget old counters (bounded memory)
            self._counts.clear()
            self._window = window
        bucket = f"{key}:{window}"
        self._counts[bucket] = self._counts.get(bucket, 0) + 1
        retry_after = window_seconds - (now % window_seconds)
        return self._counts[bucket] <= limit, retry_after


class RedisRateLimiter:
    """Shared across all API replicas. INCR + EXPIRE in one round trip (pipeline)."""

    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    async def hit(self, key: str, limit: int, window_seconds: int = 60) -> tuple[bool, int]:
        now = int(time.time())
        bucket = f"{key}:{now // window_seconds}"
        try:
            async with self.redis.pipeline(transaction=True) as pipe:
                pipe.incr(bucket)
                pipe.expire(bucket, window_seconds)
                count, _ = await pipe.execute()
        except RedisError:
            # Fail open: a Redis outage should not take the whole API down.
            return True, 0
        return int(count) <= limit, window_seconds - (now % window_seconds)
