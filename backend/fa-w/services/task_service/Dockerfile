FROM python:3.12-slim

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Copy workspace root files
COPY pyproject.toml uv.lock ./

# Copy shared packages and this service
COPY packages/ packages/
COPY services/task_service/ services/task_service/

# Install dependencies
RUN uv sync --frozen --no-dev

ARG PORT=8000
ENV PORT=${PORT}
EXPOSE ${PORT}

CMD [".venv/bin/python", "-m", "services.task_service.main"]
# CMD uv run fastapi run services/task_service/main.py --proxy-headers --port $PORT
