"""Live updates via Server-Sent Events (SSE).

Why SSE and not WebSockets? Updates flow one way (server → browser), SSE works over plain
HTTP through proxies/ingresses, and the browser reconnects automatically.

Flow: worker consumes RabbitMQ event → publishes to Redis channel `sanad:live:<tenant>` →
every API replica subscribed for that tenant pushes it to its connected browsers.
"""

import time
from collections.abc import AsyncIterator

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.api.deps import PrincipalDep
from app.core.live import live_channel
from app.domain.enums import Role

router = APIRouter(prefix="/api/v1", tags=["stream"])

HEARTBEAT_SECONDS = 15


@router.get("/stream", operation_id="streamEvents", response_class=StreamingResponse)
async def stream_events(request: Request, principal: PrincipalDep) -> StreamingResponse:
    principal.require(Role.AGENT, Role.MANAGER)
    channel = live_channel(principal.tenant_id)
    redis = request.app.state.redis

    async def events() -> AsyncIterator[str]:
        pubsub = redis.pubsub()
        await pubsub.subscribe(channel)
        try:
            yield "retry: 5000\n\n"  # tell the browser how long to wait before reconnecting
            last_beat = time.monotonic()
            while not await request.is_disconnected():
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if message is not None:
                    yield f"event: request\ndata: {message['data']}\n\n"
                elif time.monotonic() - last_beat >= HEARTBEAT_SECONDS:
                    # Comment line keeps idle connections open through load balancers.
                    yield ": heartbeat\n\n"
                    last_beat = time.monotonic()
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.aclose()

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},  # disable nginx buffering
    )
