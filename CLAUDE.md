# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Fadrill is a microservices monorepo with a Python backend (uv workspace) and a React frontend. The backend uses FastAPI with MongoDB (PyMongo).

## Repository Layout

```
backend/fa-w/           # uv workspace root
  services/           # Microservices (each with own pyproject.toml)
    client-service/   # Client management (primary service)
    user-service/     # User management
  packages/           # Shared libraries
    service-common/   # Cross-service utilities (health checks, etc.)
frontend/apps/        # Frontend apps (pnpm)
  dashboard/          # React 19 + TypeScript + Vite dashboard app
    src/features/     # Feature-based modules (e.g., tasks)
    src/components/   # Shared components
    src/assets/       # Static assets
```

## Common Commands

All backend commands run from `backend/fa-w/`:

```bash
make setup            # uv sync (install all workspace deps)
make dev              # fastapi dev (runs client-service with hot-reload)
make clean            # Remove .venv, __pycache__, *.egg-info

uv run pytest         # Run tests (pytest with --import-mode=importlib)
```

To run a specific service manually:
```bash
uv run uvicorn services.client-service.main:app --reload
uv run uvicorn services.user-service.main:app --reload
```

## Frontend Commands

All frontend commands run from `frontend/apps/dashboard/`:

```bash
pnpm dev              # Start Vite dev server
pnpm build            # TypeScript compile + Vite build
pnpm lint             # Run ESLint
pnpm preview          # Preview production build
```

## Architecture

- **uv workspace monorepo**: Services and packages are workspace members. Services depend on shared packages (e.g., `service-common`) via workspace dependencies in their `pyproject.toml`.
- **Service bootstrap pattern**: Each service creates a FastAPI app in `main.py` and includes the shared health router from `service-common`.
- **Python >=3.12** required. FastAPI entrypoint configured as `services.client-service.main:app`.
- **Frontend stack**: React 19, TypeScript 5.9, Vite 8, pnpm. Feature-based folder structure under `src/features/`. API calls proxied via `/api/` prefix.
- **Tech stack** (from README): uv, FastAPI, MongoDB, Docker, MQTT, InfluxDB, Playwright.
