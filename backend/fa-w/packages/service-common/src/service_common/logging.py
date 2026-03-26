import logging
import logging.config

from pythonjsonlogger.core import RESERVED_ATTRS

from .context import request_id_var, session_id_var, user_id_var, username_var

# Exclude uvicorn's color_message from JSON output.
_RESERVED = list(RESERVED_ATTRS) + ["color_message"]


class _ContextFilter(logging.Filter):
    """Inject request-scoped context vars into every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get(None) or "unknown"
        session_id = session_id_var.get("anonymous")
        user_id = user_id_var.get("anonymous")
        username = username_var.get("anonymous")
        if session_id != "anonymous":
            record.session_id = session_id
        if user_id != "anonymous":
            record.user_id = user_id
        if username != "anonymous":
            record.username = username
        return True


LOG_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "context": {"()": _ContextFilter},
    },
    "formatters": {
        "json": {
            "()": "pythonjsonlogger.json.JsonFormatter",
            "fmt": "%(levelname)s %(name)s %(message)s %(request_id)s",
            "rename_fields": {
                "levelname": "level",
                "name": "logger",
            },
            "defaults": {
                "request_id": "unknown",
            },
            "reserved_attrs": _RESERVED,
            "timestamp": True,
        },
    },
    "handlers": {
        "stdout": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "formatter": "json",
            "filters": ["context"],
        },
    },
    "loggers": {
        "uvicorn": {"handlers": ["stdout"], "propagate": False},
        "uvicorn.error": {"handlers": ["stdout"], "propagate": False},
        # Disabled — RequestLoggingMiddleware logs requests as structured JSON.
        "uvicorn.access": {"handlers": [], "level": "WARNING", "propagate": False},
    },
    "root": {
        "handlers": ["stdout"],
        "level": "INFO",
    },
}


def setup_logging(level: str = "INFO") -> None:
    """Apply JSON logging config. Call before uvicorn.run(log_config=None)."""
    LOG_CONFIG["root"]["level"] = level
    LOG_CONFIG["loggers"]["uvicorn"]["level"] = level
    LOG_CONFIG["loggers"]["uvicorn.error"]["level"] = level
    logging.config.dictConfig(LOG_CONFIG)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
