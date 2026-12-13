"""Worker entrypoint:  python -m sanad_worker.main

Runs three loops in one process (outbox relay, consumers, SLA monitor) and shuts down
gracefully on SIGTERM. Kubernetes sends SIGTERM before killing a pod during rollouts.
"""

import asyncio
import signal

import aio_pika
import structlog
from app.core.logging import configure_logging
from app.db.session import create_engine, create_session_factory
from prometheus_client import start_http_server
from redis.asyncio import Redis

from sanad_worker.config import get_worker_settings
from sanad_worker.consumers import live_updates_handler, make_consumer, notifications_handler
from sanad_worker.relay import OutboxRelay
from sanad_worker.sla_monitor import SlaMonitor
from sanad_worker.topology import LIVE_UPDATES, NOTIFICATIONS, declare_topology

log = structlog.get_logger(__name__)


async def health_server(port: int) -> asyncio.Server:
    """Minimal HTTP endpoint for the Kubernetes liveness probe."""

    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        await reader.readline()
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok")
        await writer.drain()
        writer.close()

    return await asyncio.start_server(handle, "0.0.0.0", port)  # noqa: S104  (inside the pod)


async def main() -> None:
    settings = get_worker_settings()
    configure_logging(settings.log_level, settings.log_json)

    engine = create_engine(settings)
    session_factory = create_session_factory(engine)
    redis = Redis.from_url(settings.redis_url, decode_responses=True)

    connection = await aio_pika.connect_robust(settings.rabbitmq_url)  # auto-reconnects
    publish_channel = await connection.channel(publisher_confirms=True)
    exchange, _ = await declare_topology(publish_channel)

    consume_channel = await connection.channel()
    await consume_channel.set_qos(prefetch_count=settings.prefetch_count)  # backpressure
    _, queues = await declare_topology(consume_channel)
    await queues[LIVE_UPDATES.name].consume(
        make_consumer("live-updates", session_factory, live_updates_handler(redis))
    )
    await queues[NOTIFICATIONS.name].consume(
        make_consumer("notifications", session_factory, notifications_handler)
    )

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:
            # Windows asyncio has no Unix signal handlers; Ctrl+C still stops the worker.
            pass

    health = await health_server(settings.health_port)
    start_http_server(settings.metrics_port)  # /metrics for Prometheus
    relay = OutboxRelay(
        session_factory, exchange, settings.relay_batch_size, settings.relay_poll_seconds
    )
    monitor = SlaMonitor(session_factory, settings.sla_check_seconds)
    log.info("worker_started")

    await asyncio.gather(relay.run(stop), monitor.run(stop))

    log.info("worker_stopping")
    health.close()
    await connection.close()
    await redis.aclose()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
