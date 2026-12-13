"""Domain errors and RFC 9457 problem+json responses.

Services raise domain errors (NotFound, VersionConflict, ...). They know nothing about HTTP.
The handlers here translate them into one consistent JSON error shape for every endpoint.
"""

from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

PROBLEM_BASE = "https://sanad.example/problems"
log = structlog.get_logger(__name__)


class DomainError(Exception):
    status: int = 400
    type_: str = "bad-request"
    title: str = "Bad request"

    def __init__(self, detail: str | None = None) -> None:
        super().__init__(detail or self.title)
        self.detail = detail or self.title


class NotFoundError(DomainError):
    status, type_, title = 404, "not-found", "Resource not found"


class VersionConflictError(DomainError):
    status, type_, title = 409, "version-conflict", "The resource was modified by someone else"


class InvalidTransitionError(DomainError):
    status, type_, title = 409, "invalid-transition", "Status transition not allowed"


class IdempotencyKeyReuseError(DomainError):
    status, type_, title = (
        409,
        "idempotency-key-reuse",
        "Idempotency key used with a different body",
    )


class ForbiddenError(DomainError):
    status, type_, title = 403, "forbidden", "You do not have permission for this action"


class UnauthorizedError(DomainError):
    status, type_, title = 401, "unauthorized", "Authentication required"


class RateLimitedError(DomainError):
    status, type_, title = 429, "rate-limited", "Too many requests"

    def __init__(self, retry_after: int) -> None:
        super().__init__(f"Retry after {retry_after} seconds")
        self.retry_after = retry_after


def problem(
    request: Request,
    status: int,
    type_: str,
    title: str,
    detail: str | None = None,
    headers: dict[str, str] | None = None,
    **extra: Any,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": f"{PROBLEM_BASE}/{type_}",
        "title": title,
        "status": status,
        "instance": request.url.path,
        "request_id": structlog.contextvars.get_contextvars().get("request_id"),
    }
    if detail:
        body["detail"] = detail
    body.update(extra)
    return JSONResponse(
        body, status_code=status, media_type="application/problem+json", headers=headers
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _domain(request: Request, exc: DomainError) -> JSONResponse:
        headers = None
        if isinstance(exc, RateLimitedError):
            headers = {"Retry-After": str(exc.retry_after)}
        if isinstance(exc, UnauthorizedError):
            headers = {"WWW-Authenticate": "Bearer"}
        return problem(request, exc.status, exc.type_, exc.title, exc.detail, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
        return problem(request, 422, "validation-error", "Request validation failed", errors=errors)

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return problem(request, exc.status_code, "http-error", str(exc.detail))

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        # Log the full stack trace, but never leak internals to the client.
        log.exception("unhandled_error", path=request.url.path)
        return problem(request, 500, "internal-error", "Internal server error")
