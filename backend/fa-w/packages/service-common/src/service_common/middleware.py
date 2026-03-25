import logging
import time
import uuid

from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp, Receive, Scope, Send

from .context import request_id_var, session_id_var, user_id_var, username_var

logger = logging.getLogger(__name__)

METHODS_WITH_BODY = {"POST", "PUT", "PATCH"}

_ERROR_BODY = b'{"detail":"Content-Type must be application/json"}'


class RequireJsonMiddleware:
    """Return 415 when a request carries a body but no JSON content-type.

    Implemented as a pure ASGI middleware (no BaseHTTPMiddleware overhead).
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope)

        if request.method in METHODS_WITH_BODY and _has_body(request):
            content_type = request.headers.get("content-type", "")
            if "application/json" not in content_type:
                response = Response(
                    content=_ERROR_BODY,
                    status_code=415,
                    media_type="application/json",
                )
                await response(scope, receive, send)
                return

        await self.app(scope, receive, send)


class RequestLoggingMiddleware:
    """Log every request with method, path, status code, duration, and request_id."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        rid = uuid.uuid4().hex
        token = request_id_var.set(rid)
        try:
            start = time.perf_counter()
            status_code = 0

            async def send_wrapper(message):
                nonlocal status_code
                if message["type"] == "http.response.start":
                    status_code = message["status"]
                    headers = list(message.get("headers", []))
                    headers.append((b"x-request-id", rid.encode()))
                    message["headers"] = headers
                await send(message)

            request = Request(scope)
            await self.app(scope, receive, send_wrapper)

            # Read user info from request.state (set by get_current_user)
            # and propagate to context vars so the JSON formatter picks them up.
            session_id_var.set(getattr(request.state, "session_id", "anonymous"))
            user_id_var.set(getattr(request.state, "user_id", "anonymous"))
            username_var.set(getattr(request.state, "username", "anonymous"))

            duration_ms = round((time.perf_counter() - start) * 1000, 1)
            logger.info(
                "%s %s %d",
                request.method,
                request.url.path,
                status_code,
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": status_code,
                    "duration_ms": duration_ms,
                },
            )
        finally:
            request_id_var.reset(token)


def _has_body(request: Request) -> bool:
    """Check whether the request is expected to carry a body."""
    # Chunked transfer → no content-length but still has a body
    if request.headers.get("transfer-encoding"):
        return True
    try:
        return int(request.headers.get("content-length", "0")) > 0
    except ValueError:
        return False
