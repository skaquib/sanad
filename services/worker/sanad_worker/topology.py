"""RabbitMQ topology: exchanges, queues, bindings and dead-lettering. Declared idempotently
at startup, so a fresh broker (e.g. a new on-prem install) is configured automatically.

    API ──(outbox)──▶ relay ──▶ [sanad.events]  (topic exchange)
                                   │ request.#                   ─▶ sanad.live-updates
                                   │ request.created/sla_breached ─▶ sanad.notifications
    failed messages ─▶ [sanad.dlx] ─▶ sanad.dlq   (inspect, fix, replay)
"""

from dataclasses import dataclass

import aio_pika
from aio_pika.abc import AbstractChannel, AbstractExchange, AbstractQueue

EVENTS_EXCHANGE = "sanad.events"
DEAD_LETTER_EXCHANGE = "sanad.dlx"
DEAD_LETTER_QUEUE = "sanad.dlq"


@dataclass(frozen=True)
class QueueSpec:
    name: str
    bindings: tuple[str, ...]


LIVE_UPDATES = QueueSpec("sanad.live-updates", ("request.#",))
NOTIFICATIONS = QueueSpec("sanad.notifications", ("request.created", "request.sla_breached"))
QUEUES = (LIVE_UPDATES, NOTIFICATIONS)


async def declare_topology(
    channel: AbstractChannel,
) -> tuple[AbstractExchange, dict[str, AbstractQueue]]:
    events = await channel.declare_exchange(
        EVENTS_EXCHANGE, aio_pika.ExchangeType.TOPIC, durable=True
    )
    dlx = await channel.declare_exchange(
        DEAD_LETTER_EXCHANGE, aio_pika.ExchangeType.FANOUT, durable=True
    )
    dlq = await channel.declare_queue(DEAD_LETTER_QUEUE, durable=True)
    await dlq.bind(dlx)

    queues: dict[str, AbstractQueue] = {}
    for spec in QUEUES:
        queue = await channel.declare_queue(
            spec.name,
            durable=True,  # survives broker restart
            arguments={
                "x-dead-letter-exchange": DEAD_LETTER_EXCHANGE,
                "x-queue-type": "quorum",  # replicated queue type for RabbitMQ clusters
            },
        )
        for key in spec.bindings:
            await queue.bind(events, routing_key=key)
        queues[spec.name] = queue
    return events, queues
