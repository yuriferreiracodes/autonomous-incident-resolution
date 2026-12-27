import json
import logging
from collections import deque
from contextvars import ContextVar
from datetime import UTC, datetime

# Each request has its own value, even when requests run at the same time
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

# Fields passed with `extra={...}` that we want in the JSON output
EXTRA_FIELDS = ("method", "path", "status_code", "duration_ms", "incident_id")


def to_dict(record: logging.LogRecord) -> dict:
    data = {
        "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
        "level": record.levelname,
        "logger": record.name,
        "message": record.getMessage(),
        "request_id": request_id_var.get(),
    }
    for field in EXTRA_FIELDS:
        if hasattr(record, field):
            data[field] = getattr(record, field)
    return data


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data = to_dict(record)
        if record.exc_info:
            data["exception"] = self.formatException(record.exc_info)
        return json.dumps(data, default=str)


class RecentLogsHandler(logging.Handler):
    """Keep the last log lines in memory, so an incident can include them."""

    def __init__(self, capacity: int = 500):
        super().__init__(level=logging.INFO)
        self._records: deque[dict] = deque(maxlen=capacity)

    def emit(self, record: logging.LogRecord) -> None:
        self._records.append(to_dict(record))

    def for_request(self, request_id: str) -> list[dict]:
        return [entry for entry in list(self._records) if entry["request_id"] == request_id]


recent_logs = RecentLogsHandler()


def configure_logging() -> None:
    console = logging.StreamHandler()
    console.setFormatter(JsonFormatter())

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.handlers = [console]

    # Only our own logs are useful as evidence
    app_logger = logging.getLogger("app")
    if recent_logs not in app_logger.handlers:
        app_logger.addHandler(recent_logs)

    # Uvicorn has its own handlers. Send its logs to ours, so every line is JSON.
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(name)
        logger.handlers = []
        logger.propagate = True
    # Our middleware already logs each request
    logging.getLogger("uvicorn.access").disabled = True
    # HTTP clients log each call at INFO level
    for name in ("httpx", "httpx2"):
        logging.getLogger(name).setLevel(logging.WARNING)
