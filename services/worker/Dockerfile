# syntax=docker/dockerfile:1.7
# Build context is services/ (the worker depends on the api package via a path dependency).
#   docker build -f services/worker/Dockerfile services/

FROM python:3.12-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /src
COPY api ./api
COPY worker/pyproject.toml worker/uv.lock ./worker/
RUN --mount=type=cache,target=/root/.cache/uv \
    cd worker && uv sync --frozen --no-dev --no-install-project --no-editable
COPY worker/sanad_worker ./worker/sanad_worker
RUN --mount=type=cache,target=/root/.cache/uv \
    cd worker && uv sync --frozen --no-dev --no-editable

FROM python:3.12-slim AS runtime
RUN groupadd --system --gid 10001 sanad && useradd --system --uid 10001 --gid sanad sanad
WORKDIR /app
COPY --from=builder --chown=sanad:sanad /src/worker/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER 10001
EXPOSE 8001
CMD ["python", "-m", "sanad_worker.main"]
