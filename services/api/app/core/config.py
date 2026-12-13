"""Typed, validated configuration (12-factor: everything comes from environment variables).

The app refuses to start with an invalid config. That's much better than failing at 3am
on the first request that touches the broken setting.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SANAD_", env_file=".env", extra="ignore")

    app_name: str = "sanad-api"
    version: str = "1.0.0"
    environment: Literal["local", "test", "staging", "production"] = "local"
    log_level: str = "INFO"
    log_json: bool = True

    database_url: str = "postgresql+asyncpg://sanad:sanad@localhost:5432/sanad"
    db_pool_size: int = Field(default=10, ge=1, le=100)
    db_max_overflow: int = Field(default=10, ge=0, le=100)

    redis_url: str = "redis://localhost:6379/0"
    rabbitmq_url: str = "amqp://sanad:sanad@localhost:5672/"

    auth_mode: Literal["oidc", "dev"] = "oidc"
    oidc_issuer: str = "http://localhost:8080/realms/sanad"
    oidc_audience: str = "sanad-api"
    # Inside Kubernetes the API reaches Keycloak by an internal URL that differs from the
    # public issuer in the token. Set this to fetch keys from the internal address.
    oidc_jwks_url: str | None = None
    jwks_cache_seconds: int = 300

    default_tenant: str = "default"
    cors_origins: list[str] = ["http://localhost:3000"]
    rate_limit_per_minute: int = Field(default=120, ge=1)
    # "memory" only for local/tests. Real deployments need "redis" (shared by all replicas).
    rate_limit_backend: Literal["memory", "redis"] = "redis"
    analytics_cache_seconds: int = Field(default=5, ge=0)

    otel_enabled: bool = False
    otel_endpoint: str = "http://localhost:4317"

    @model_validator(mode="after")
    def _dev_auth_only_locally(self) -> "Settings":
        # Security guardrail: the fake-user mode can never be switched on in a real environment.
        if self.auth_mode == "dev" and self.environment not in ("local", "test"):
            raise ValueError("SANAD_AUTH_MODE=dev is only allowed in local/test environments")
        return self

    @property
    def jwks_url(self) -> str:
        return self.oidc_jwks_url or f"{self.oidc_issuer}/protocol/openid-connect/certs"


@lru_cache
def get_settings() -> Settings:
    return Settings()
