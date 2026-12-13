# syntax=docker/dockerfile:1.7
# Multi-stage build: dependencies are installed in a builder stage, and only the result
# is copied into a slim runtime image. Smaller image = faster pulls, smaller attack surface.

FROM python:3.12-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app

# 1) Dependencies first (cached layer: only rebuilt when the lockfile changes)
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

# 2) Then the source code
COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

FROM python:3.12-slim AS runtime
# Never run as root inside the container.
RUN groupadd --system --gid 10001 sanad && useradd --system --uid 10001 --gid sanad sanad
WORKDIR /app
COPY --from=builder --chown=sanad:sanad /app /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER 10001
EXPOSE 8000
# --proxy-headers: trust X-Forwarded-* from the ingress. Graceful shutdown on SIGTERM.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--timeout-graceful-shutdown", "20"]
