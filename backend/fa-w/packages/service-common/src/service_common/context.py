from contextvars import ContextVar

# Set by RequestLoggingMiddleware at request start
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

# Set by get_current_user after successful JWT validation
session_id_var: ContextVar[str] = ContextVar("session_id", default="anonymous")
user_id_var: ContextVar[str] = ContextVar("user_id", default="anonymous")
username_var: ContextVar[str] = ContextVar("username", default="anonymous")
