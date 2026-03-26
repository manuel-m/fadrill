SHELL := /bin/bash

include .env
export

.PHONY: \
session-dev \
setup \
setup-backend \
clean \
dev-backend \
dev-frontend \
test \
mongosh \
seed \
generate-api \
up \
down \
reset \
reset-keycloak \
migrate \
migrate-up \
migrate-down \
migrate-reset \
e2e-setup \
e2e-up \
e2e-down \
e2e-frontend \
e2e \
e2e-ui \
e2e-docker

session-dev:
	script -f -q dev-session.log


reset:
	docker compose down -v --rmi local --remove-orphans
	docker compose -f docker-compose.infra.yml down -v --rmi local --remove-orphans

reset-keycloak:
	docker compose -f docker-compose.infra.yml down keycloak -v && docker compose -f docker-compose.infra.yml up -d keycloak

up:
	docker compose -f docker-compose.infra.yml up -d --wait
	docker compose up --build -d

down:
	docker compose down

clean: 
	cd backend/fa-w && rm -rf .venv && find -name "__pycache__" | xargs rm -fr && find -name "*.egg-info" | xargs rm -fr

setup-frontend:
	cd frontend/apps && pnpm create vite@latest dashboard 

setup-backend:
	cd backend/fa-w && uv sync

mongosh:
	docker exec -it mongo-training mongosh -u admin -p secret

dev-backend:
	cd backend/fa-w && uv run fastapi dev

dev-frontend: generate-api
	cd frontend/apps/dashboard && pnpm run dev

test:
	cd backend/fa-w && uv run pytest
	
seed:
	cd backend/fa-w && uv run python -m services.task_service.seed

migrate:
	cd backend/fa-w && uv run python -m services.task_service.migrations $(ARGS)

migrate-up:
	cd backend/fa-w && uv run python -m services.task_service.migrations --up

migrate-down:
	cd backend/fa-w && uv run python -m services.task_service.migrations --down

migrate-reset:
	cd backend/fa-w && uv run python -m services.task_service.migrations --target 0

generate-api:
	cd frontend/apps/dashboard && pnpm run generate-api

e2e-setup:
	cd e2e && pnpm install && pnpm exec playwright install chromium

e2e-up:
	docker compose -f docker-compose.e2e.yml up --build -d --wait

e2e-down:
	docker compose -f docker-compose.e2e.yml down

e2e-frontend:
	cd frontend/apps/dashboard && VITE_KEYCLOAK_URL=http://localhost:8181 pnpm dev --port 5174

e2e:
	cd e2e && pnpm test

e2e-ui:
	cd e2e && pnpm test -- --ui

e2e-docker:
	docker compose -f docker-compose.e2e.yml up --build --exit-code-from playwright playwright

