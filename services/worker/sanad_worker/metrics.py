"""Worker metrics. Outbox lag is the key one: if it grows, events aren't flowing and the
dashboard and notifications go stale even though the API looks healthy."""

from prometheus_client import Counter, Gauge

OUTBOX_PUBLISHED = Counter("sanad_outbox_published_total", "Outbox messages published")
OUTBOX_PUBLISH_FAILURES = Counter("sanad_outbox_publish_failures_total", "Outbox publish errors")
OUTBOX_LAG_SECONDS = Gauge(
    "sanad_outbox_oldest_unpublished_age_seconds", "Age of the oldest unpublished outbox row"
)
MESSAGES_PROCESSED = Counter(
    "sanad_messages_processed_total", "Messages handled by consumers", ["consumer", "result"]
)
SLA_BREACHES = Counter("sanad_sla_breaches_detected_total", "Requests newly flagged as breached")
