from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.main import create_app


def alert(status="firing", **labels):
    return {
        "receiver": "incident-app",  # extra fields are ignored
        "alerts": [
            {
                "status": status,
                "labels": {"alertname": "HighErrorRate", "service": "checkout"} | labels,
                "annotations": {"summary": "5xx rate is above 5%"},
            }
        ],
    }


def test_alert_opens_and_resolves_an_incident(client):
    incident_id = client.post("/webhooks/alerts", json=alert()).json()["incident_ids"][0]
    incident = client.get(f"/incidents/{incident_id}").json()
    assert incident["title"] == "HighErrorRate"
    assert incident["message"] == "5xx rate is above 5%"
    assert incident["status"] == "open"

    client.post("/webhooks/alerts", json=alert(status="resolved"))
    assert client.get(f"/incidents/{incident_id}").json()["status"] == "resolved"


def test_resolved_alert_without_incident_is_ignored(client):
    response = client.post("/webhooks/alerts", json=alert(status="resolved"))

    assert response.json() == {"incident_ids": []}


def test_different_labels_are_different_incidents(client):
    client.post("/webhooks/alerts", json=alert())
    client.post("/webhooks/alerts", json=alert(service="billing"))

    assert len(client.get("/incidents").json()) == 2


def test_invalid_payload(client):
    assert client.post("/webhooks/alerts", json={"alerts": [{}]}).status_code == 422


def test_token(settings):
    settings.webhook_token = SecretStr("s3cret")
    with TestClient(create_app(settings)) as client:
        for headers, expected in [
            ({}, 401),
            ({"Authorization": "Bearer wrong"}, 401),
            ({"Authorization": "Bearer s3cret"}, 200),
        ]:
            response = client.post("/webhooks/alerts", json=alert(), headers=headers)
            assert response.status_code == expected
