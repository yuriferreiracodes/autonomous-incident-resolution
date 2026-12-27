import hashlib
import linecache
import re
import traceback
from pathlib import Path

from app.logging_config import recent_logs
from app.schemas import AlertPayload, Evidence, NewIncident

APP_DIR = Path(__file__).parent
LINES_AROUND_ERROR = 6

# Evidence goes to the AI and maybe to GitHub. This is a safety net, not a guarantee.
SECRET_PATTERNS = [
    (re.compile(r"\b(?:sk-|gh[pousr]_|github_pat_)[\w-]{8,}"), "[REDACTED]"),
    (re.compile(r"(?i)\b(bearer\s+)[\w.~+/=-]{8,}"), r"\1[REDACTED]"),
    (
        re.compile(r"(?i)\b([\w-]*(?:password|secret|token|api_?key)[\"']?\s*[=:]\s*)[^\s,;&]+"),
        r"\1[REDACTED]",
    ),
    (re.compile(r"(://[^/\s:@]*:)[^/\s@]+@"), r"\1[REDACTED]@"),
]


def redact(text: str) -> str:
    for pattern, replacement in SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def _fingerprint(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]


def _source_around(frame: traceback.FrameSummary) -> str:
    lines = linecache.getlines(frame.filename)
    start = max(frame.lineno - LINES_AROUND_ERROR, 1)
    end = min(frame.lineno + LINES_AROUND_ERROR, len(lines))
    return "\n".join(
        f"{'>' if number == frame.lineno else ' '} {number:4} | {lines[number - 1].rstrip()}"
        for number in range(start, end + 1)
    )


def incident_from_exception(exc: Exception, method: str, path: str, request_id: str) -> NewIncident:
    """Collect the evidence for an error in our own code."""
    error_type = type(exc).__name__
    message = redact(str(exc))
    # Library frames and our own middleware are noise
    frames = [
        frame
        for frame in traceback.extract_tb(exc.__traceback__)
        if Path(frame.filename).is_relative_to(APP_DIR) and frame.name != "handle_request"
    ]
    last = frames[-1] if frames else None
    relative = str(Path(last.filename).relative_to(APP_DIR.parent)) if last else "unknown"
    function = last.name if last else "unknown"

    trace = "".join(traceback.format_list(frames)).replace(f"{APP_DIR.parent}/", "")
    logs = [entry | {"message": redact(entry["message"])} for entry in recent_logs.for_request(request_id)]
    return NewIncident(
        source="app",
        # No line number and no message: they change, but the error is still the same
        fingerprint=_fingerprint("app", error_type, relative, function),
        title=f"{error_type} in {method} {path}",
        message=message,
        evidence=Evidence(
            traceback=redact(f"{trace}{error_type}: {message}"),
            location=f"{relative}:{last.lineno} ({function})" if last else None,
            source_code=redact(_source_around(last)) if last else None,
            logs=logs,
        ),
    )


def alert_fingerprint(alert: AlertPayload) -> str:
    labels = ",".join(f"{key}={value}" for key, value in sorted(alert.labels.items()))
    return _fingerprint("webhook", alert.fingerprint or labels)


def incident_from_alert(alert: AlertPayload) -> NewIncident:
    summary = alert.annotations.get("summary") or alert.annotations.get("description", "")
    details = alert.model_dump(include={"labels", "annotations"})
    for group in details.values():
        for key, value in group.items():
            # Include the key, so that {"password": "..."} is found too
            group[key] = redact(f"{key}={value}").removeprefix(f"{key}=")
    return NewIncident(
        source="webhook",
        fingerprint=alert_fingerprint(alert),
        title=redact(alert.labels.get("alertname", "Unnamed alert")),
        message=redact(summary),
        evidence=Evidence(alert=details),
    )
