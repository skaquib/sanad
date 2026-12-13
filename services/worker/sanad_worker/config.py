from functools import lru_cache

from app.core.config import Settings
from pydantic import Field


class WorkerSettings(Settings):
    """Same SANAD_* variables as the API, plus worker-only knobs."""

    app_name: str = "sanad-worker"
    relay_batch_size: int = Field(default=100, ge=1, le=1000)
    relay_poll_seconds: float = Field(default=1.0, gt=0)
    sla_check_seconds: float = Field(default=60.0, gt=0)
    prefetch_count: int = Field(default=20, ge=1)
    health_port: int = 8001
    metrics_port: int = 9100


@lru_cache
def get_worker_settings() -> WorkerSettings:
    return WorkerSettings()
