"""OWASP-recommended HTTP response headers for an API."""

from starlette.types import ASGIApp, Message, Receive, Scope, Send

_BASE_HEADERS = [
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"no-referrer"),
    (b"content-security-policy", b"default-src 'none'; frame-ancestors 'none'"),
    (b"cross-origin-resource-policy", b"same-site"),
]


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp, hsts: bool) -> None:
        self.app = app
        self.headers = list(_BASE_HEADERS)
        if hsts:  # only behind TLS; never on plain-HTTP localhost
            self.headers.append(
                (b"strict-transport-security", b"max-age=31536000; includeSubDomains")
            )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        is_docs = scope.get("path", "").startswith(("/docs", "/openapi.json"))

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = message.setdefault("headers", [])
                # Swagger UI needs to load its own scripts, so it gets no CSP.
                headers.extend(
                    h for h in self.headers if not (is_docs and h[0] == b"content-security-policy")
                )
                if scope.get("path", "").startswith("/api/"):
                    headers.append((b"cache-control", b"no-store"))  # never cache personal data
            await send(message)

        await self.app(scope, receive, send_wrapper)
