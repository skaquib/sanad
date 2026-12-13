"""Structured JSON logging.

Every log line is a JSON object with the same fields (timestamp, level, event, request_id,
trace_id, ...). Loki/Splunk/ELK can then filter by any field, e.g. all lines for one request.
"""

import logging
import sys

import structlog


def configure_logging(level: str = "INFO", json: bool = True) -> None:
    from app.core.telemetry import add_trace_context

    shared: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,  # adds request_id etc. bound per request
        add_trace_context,  # adds trace_id/span_id when tracing is on
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    renderer: structlog.types.Processor = (
        structlog.processors.JSONRenderer() if json else structlog.dev.ConsoleRenderer()
    )
    structlog.configure(
        processors=[*shared, renderer],
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelName(level)),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=True,
    )
    # Route uvicorn/sqlalchemy stdlib logs through the same level.
    logging.basicConfig(level=level, stream=sys.stdout, format="%(message)s")
    logging.getLogger("uvicorn.access").disabled = True  # we write our own access log


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)  # type: ignore[no-any-return]
