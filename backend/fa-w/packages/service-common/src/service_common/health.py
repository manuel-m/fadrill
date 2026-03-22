from fastapi import APIRouter
from fastapi_health import health

def get_health_router(checks: list | None = None):
    router = APIRouter()
    
    health_checks = checks or []
    
    router.add_api_route(
        "/health", 
        health(health_checks),
        tags=["System"],
        summary="Health Check"
    )
    return router