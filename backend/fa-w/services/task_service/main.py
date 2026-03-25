from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from service_common.config import get_settings
from service_common.database import close_db, get_db
from service_common.health import get_health_router
from service_common.logging import setup_logging
from service_common.middleware import RequestLoggingMiddleware, RequireJsonMiddleware

from . import crud
from .routes import tasks_router, users_router

setup_logging()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # --- STARTUP  ---
    settings = get_settings()
    db = get_db(settings)
    crud.ensure_indexes(db)

    yield

    # --- SHUTDOWN  ---
    close_db(settings)


settings = get_settings()

app = FastAPI(
    lifespan=lifespan,
    swagger_ui_init_oauth={
        "clientId": settings.keycloak_client_id,
        "usePkceWithAuthorizationCodeGrant": True,
    },
)

app.add_middleware(RequireJsonMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.include_router(get_health_router())
app.include_router(tasks_router)
app.include_router(users_router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, log_config=None, proxy_headers=True)
