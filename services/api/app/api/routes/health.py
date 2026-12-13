"""Kubernetes probes.

- /healthz (liveness): "is the process alive?" Never checks dependencies; otherwise a DB blip
  makes Kubernetes restart every pod at once.
- /readyz (readiness): "can I serve traffic?" Checks dependencies; failing removes the pod from
  the Service's endpoints without restarting it.
"""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.schemas.common import Health

router = APIRouter(tags=["health"])


@router.get("/healthz", response_model=Health, operation_id="healthz")
async def healthz() -> Health:
    return Health(status="ok")


@router.get(
    "/readyz", response_model=Health, responses={503: {"model": Health}}, operation_id="readyz"
)
async def readyz(request: Request) -> Health | JSONResponse:
    checks: dict[str, str] = {}
    try:
        async with request.app.state.engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "unavailable"
    try:
        await request.app.state.redis.ping()
        checks["redis"] = "ok"
    except Exception:
        # Redis is a cache/fan-out: the API still works without it, so report but stay ready.
        checks["redis"] = "degraded"

    if checks["database"] == "ok":
        return Health(status="ok", checks=checks)
    return JSONResponse({"status": "unavailable", "checks": checks}, status_code=503)
