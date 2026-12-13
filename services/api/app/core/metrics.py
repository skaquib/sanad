"""Prometheus metrics.

RED method for every HTTP route: Rate (requests/s), Errors (5xx ratio), Duration (latency
histogram). These three answer "is the service healthy?" and feed the SLOs in docs/slo.md.

Labels use the ROUTE TEMPLATE (/api/v1/requests/{request_id}), never the raw path:
one label value per request id would create millions of time series and crash Prometheus.
"""

import time

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

HTTP_REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "route", "status"])
HTTP_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency",
    ["method", "route"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.5, 5.0),  # 0.3 = our p95 SLO
)

# Business metrics: what the product is doing, not just the server.
REQUESTS_CREATED = Counter("sanad_requests_created_total", "Service requests created", ["priority"])
STATUS_TRANSITIONS = Counter(
    "sanad_status_transitions_total", "Request status transitions", ["to_status"]
)

_SKIP = {"/metrics", "/healthz", "/readyz"}


class MetricsMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope.get("path") in _SKIP:
            await self.app(scope, receive, send)
            return
        start = time.perf_counter()
        status = 500

        async def send_wrapper(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            route = scope.get("route")
            template = getattr(route, "path", "unmatched")
            method = scope.get("method", "GET")
            # SSE streams stay open for minutes; exclude them from the latency histogram.
            if template != "/api/v1/stream":
                HTTP_LATENCY.labels(method, template).observe(time.perf_counter() - start)
            HTTP_REQUESTS.labels(method, template, str(status)).inc()


async def metrics_endpoint(_: Request) -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
