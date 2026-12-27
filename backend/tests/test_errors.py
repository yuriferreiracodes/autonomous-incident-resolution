import json
import logging

import pytest

from app.logging_config import JsonFormatter


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["X-Request-ID"]


@pytest.mark.parametrize(
    ("path", "error_type"),
    [
        ("/errors/division", "ZeroDivisionError"),
        ("/errors/missing-key", "KeyError"),
        ("/errors/timeout", "TimeoutError"),
    ],
)
def test_error_creates_an_incident_with_evidence(client, path, error_type):
    response = client.post(path)

    assert response.status_code == 500
    body = response.json()
    assert body["request_id"] == response.headers["X-Request-ID"]
    assert "Traceback" not in response.text

    incident = client.get(f"/incidents/{body['incident_id']}").json()
    assert incident["title"] == f"{error_type} in POST {path}"
    assert incident["status"] == "open"
    evidence = incident["evidence"]
    assert evidence["location"].startswith("app/routers/errors.py:")
    assert "\n>" in evidence["source_code"]
    assert "handle_request" not in evidence["traceback"]
    assert {log["request_id"] for log in evidence["logs"]} == {body["request_id"]}
    assert len(evidence["logs"]) == 2


def test_same_error_is_counted_once(client):
    first = client.post("/errors/division").json()["incident_id"]
    second = client.post("/errors/division").json()["incident_id"]

    assert first == second
    incidents = client.get("/incidents").json()
    assert len(incidents) == 1
    assert incidents[0]["occurrences"] == 2


def test_response_is_still_500_when_the_incident_cannot_be_saved(client, monkeypatch):
    def broken(*args):
        raise OSError("disk full")

    monkeypatch.setattr(client.app.state.service, "record", broken)
    response = client.post("/errors/division")

    assert response.status_code == 500
    assert response.json()["incident_id"] is None


def test_logs_are_json():
    record = logging.makeLogRecord({"msg": "Hello %s", "args": ("Ada",), "status_code": 200})

    data = json.loads(JsonFormatter().format(record))

    assert data["message"] == "Hello Ada"
    assert data["status_code"] == 200
