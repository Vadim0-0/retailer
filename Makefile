.PHONY: help up dev down restart logs logs-all ps build \
        migrate migration seed shell-api shell-db \
				test test-one test-config test-down config \
				lint format validate-api config \
        ollama-list ollama-pull ollama-logs \
        ollama-pull-logs ollama-ps ollama-shell


COMPOSE = docker compose

COMPOSE_DEV = $(COMPOSE) \
	-f docker-compose.yml \
	-f docker-compose.dev.yml


COMPOSE_TEST = $(COMPOSE) \
	-p retailer-test \
	-f docker-compose.test.yml


help: ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'


# Docker

up: ## Start production stack
	$(COMPOSE) up -d --build


dev: ## Start development stack
	$(COMPOSE_DEV) up -d --build


down: ## Stop containers
	$(COMPOSE_DEV) down


restart: ## Restart API
	$(COMPOSE_DEV) restart api


logs: ## Follow API logs
	$(COMPOSE_DEV) logs -f api


logs-all: ## Follow all logs
	$(COMPOSE_DEV) logs -f


ps: ## Show container status
	$(COMPOSE_DEV) ps -a


build: ## Build containers
	$(COMPOSE_DEV) build


config: ## Validate Docker Compose configuration
	$(COMPOSE_DEV) config --quiet


# Database

migrate: ## Apply migrations
	$(COMPOSE_DEV) exec api alembic upgrade head


migration: ## Create migration
	@test -n "$(msg)" || (echo "Provide msg"; exit 1)
	$(COMPOSE_DEV) exec api alembic revision \
		--autogenerate -m "$(msg)"


seed: ## Seed game data
	$(COMPOSE_DEV) exec api python -m app.scripts.seed


# Shell

shell-api: ## Open API shell
	$(COMPOSE_DEV) exec api sh


shell-db: ## Open PostgreSQL shell
	$(COMPOSE_DEV) exec db sh -c \
		'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'


# Tests

test: ## Run integration tests in isolated PostgreSQL
	@set -e; \
	trap '$(COMPOSE_TEST) down' EXIT; \
	$(COMPOSE_TEST) run --rm --build tests


test-one: ## Run selected integration test
	@test -n "$(path)" || (echo "Provide path"; exit 1)
	@set -e; \
	trap '$(COMPOSE_TEST) down' EXIT; \
	$(COMPOSE_TEST) run --rm --build tests \
		python -m pytest -v "$(path)"


test-config: ## Validate test Docker Compose configuration
	$(COMPOSE_TEST) config --quiet


test-down: ## Stop test environment
	$(COMPOSE_TEST) down

# Code quality

lint: ## Check Python code
	$(COMPOSE_DEV) exec api ruff check app tests


format: ## Format Python code
	$(COMPOSE_DEV) exec api ruff format app tests


validate-api: ## Validate API code, formatting and schemas
	@echo "Checking Python code..."
	$(COMPOSE_DEV) exec -T api ruff check app tests

	@echo "Checking code formatting..."
	$(COMPOSE_DEV) exec -T api ruff format --check app tests

	@echo "Validating FastAPI and SQLAlchemy models..."
	$(COMPOSE_DEV) exec -T api python -c \
		"from app.main import app; from sqlalchemy.orm import configure_mappers; configure_mappers(); app.openapi()"

	@echo "API validation passed."


fix-api: ## Fix lint errors and format API code
	$(COMPOSE_DEV) exec -T api ruff check --fix app tests
	$(COMPOSE_DEV) exec -T api ruff format app tests

# Ollama

ollama-list: ## List installed AI models
	$(COMPOSE_DEV) exec ollama ollama list


ollama-pull: ## Download AI model from .env
	$(COMPOSE_DEV) run --rm ollama-pull


ollama-logs: ## Follow Ollama logs
	$(COMPOSE_DEV) logs -f ollama


ollama-pull-logs: ## Follow AI model download logs
	$(COMPOSE_DEV) logs -f ollama-pull


ollama-ps: ## Show loaded AI models
	$(COMPOSE_DEV) exec ollama ollama ps


ollama-shell: ## Open Ollama shell
	$(COMPOSE_DEV) exec ollama sh