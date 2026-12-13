# One entry point for every common task. Run `make help` to list them.
SHELL := /bin/bash
COMPOSE := docker compose -f infra/docker/compose.yaml
API := services/api
WORKER := services/worker

.DEFAULT_GOAL := help

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

up: ## Start local dependencies (Postgres, ...)
	$(COMPOSE) up -d --wait

up-obs: ## Start dependencies + Prometheus, Grafana (:3001), Tempo, Loki, OTel collector
	$(COMPOSE) --profile observability up -d

down: ## Stop local dependencies
	$(COMPOSE) --profile observability down

reset: ## Stop dependencies AND delete their data
	$(COMPOSE) down -v

install: ## Install all dependencies
	cd $(API) && uv sync
	cd $(WORKER) && uv sync
	pnpm install

migrate: ## Apply database migrations
	cd $(API) && uv run alembic upgrade head

api: ## Run the API with hot reload on :8000
	cd $(API) && uv run uvicorn app.main:app --reload --port 8000

web: ## Run the Next.js app with hot reload on :3000
	pnpm --filter @sanad/web dev

gen-api: ## Regenerate TypeScript API types from contract/openapi.yaml
	pnpm --filter @sanad/web gen:api

test-web: ## Frontend unit tests (design system + web)
	pnpm -r test

worker: ## Run the worker (outbox relay, consumers, SLA monitor)
	cd $(WORKER) && uv run python -m sanad_worker.main

test-worker: ## Worker unit tests
	cd $(WORKER) && uv run pytest

test-api: ## Backend unit + API + contract tests (no Docker needed)
	cd $(API) && uv run pytest -m "not integration"

test-integration: ## Backend integration tests against real Postgres (needs Docker)
	cd $(API) && uv run pytest -m integration

e2e: ## Browser end-to-end + accessibility tests (stack must be running)
	pnpm --filter @sanad/web test:e2e

test: test-api test-worker test-web ## All fast tests

lint-api: ## Backend lint + type-check
	cd $(API) && uv run ruff check . && uv run ruff format --check . && uv run mypy app

.PHONY: help up up-obs down reset install migrate api web gen-api test-web worker test-api test-worker test-integration e2e test lint-api
