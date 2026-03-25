import json
import logging
import sys
from datetime import datetime, timezone

from .context import request_id_var, session_id_var, user_id_var, username_var


class JSONFormatter(logging.Formatter):
    """Structured JSON log formatter compatible with Loki/Grafana."""

    def format(self, record: logging.LogRecord) -> str:
        log = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_var.get(None) or "unknown",
            "session_id": session_id_var.get("anonymous"),
            "user_id": user_id_var.get("anonymous"),
            "username": username_var.get("anonymous"),
        }
        if record.exc_info and record.exc_info[0] is not None:
            log["exception"] = self.formatException(record.exc_info)
        # Merge extra structured fields (set by middleware, app code, etc.)
        for key in ("method", "path", "status_code", "duration_ms", "service"):
            value = getattr(record, key, None)
            if value is not None:
                log[key] = value
        return json.dumps(log, default=str)


def setup_logging(service_name: str, level: str = "INFO") -> None:
    """Configure root logger and uvicorn loggers to emit JSON to stdout."""
    formatter = JSONFormatter()

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)

    # Override uvicorn loggers to use JSON format
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uv_logger = logging.getLogger(name)
        uv_logger.handlers.clear()
        uv_logger.addHandler(handler)
        uv_logger.propagate = False


# Convenience: pre-configured logger for application code
def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
