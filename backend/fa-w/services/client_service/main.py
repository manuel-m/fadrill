from fastapi import FastAPI
from service_common.health import get_health_router

app = FastAPI()


@app.get("/")
async def root():
    return {"message": "Hello, FastAPI!"}

app.include_router(get_health_router())

