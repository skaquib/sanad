"""Application factory.

`create_app()` builds a fresh app (tests create one per test). The lifespan opens shared
resources once at startup (DB pool) and closes them cleanly on shutdown (graceful SIGTERM
handling matters in Kubernetes rolling updates).
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis

from app.api.deps import enforce_rate_limit
from app.api.routes import analytics, health, requests, stream
from app.core.cache import RedisCache
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.metrics import MetricsMiddleware, metrics_endpoint
from app.core.middleware import RequestContextMiddleware
from app.core.rate_limit import InMemoryRateLimiter, RateLimiter, RedisRateLimiter
from app.core.security import JWTVerifier
from app.core.security_headers import SecurityHeadersMiddleware
from app.core.telemetry import setup_tracing
from app.db.session import create_engine, create_session_factory

log = structlog.get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level, settings.log_json)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(settings)
        app.state.engine = engine
        app.state.session_factory = create_session_factory(engine)
        setup_tracing(app, engine, settings)
        app.state.jwt_verifier = JWTVerifier(settings)
        redis = Redis.from_url(settings.redis_url, decode_responses=True)
        app.state.redis = redis
        app.state.cache = RedisCache(redis)
        limiter: RateLimiter = (
            RedisRateLimiter(redis)
            if settings.rate_limit_backend == "redis"
            else InMemoryRateLimiter()
        )
        app.state.rate_limiter = limiter
        log.info("startup", environment=settings.environment, version=settings.version)
        yield
        await redis.aclose()
        await engine.dispose()
        log.info("shutdown")

    app = FastAPI(
        title="Sanad API",
        version=settings.version,
        lifespan=lifespan,
        # Interactive docs are handy locally but are attack surface in production.
        docs_url=None if settings.environment == "production" else "/docs",
        redoc_url=None,
    )
    app.state.settings = settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-ID"],
        expose_headers=["X-Request-ID", "Retry-After"],
    )
    app.add_middleware(SecurityHeadersMiddleware, hsts=settings.environment != "local")
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(MetricsMiddleware)
    register_exception_handlers(app)

    app.include_router(health.router)
    # Scraped by Prometheus inside the cluster; the ingress does not expose it publicly.
    app.add_route("/metrics", metrics_endpoint, include_in_schema=False)
    # Every business endpoint is authenticated (via the principal) and rate limited.
    protected = [Depends(enforce_rate_limit)]
    app.include_router(requests.router, dependencies=protected)
    app.include_router(analytics.router, dependencies=protected)
    app.include_router(stream.router, dependencies=protected)
    return app


app = create_app()
