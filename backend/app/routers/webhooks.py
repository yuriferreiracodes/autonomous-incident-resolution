import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.dependencies import ServiceDep, SettingsDep
from app.schemas import AlertWebhook, WebhookResult

bearer = HTTPBearer(auto_error=False)


def check_token(
    settings: SettingsDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> None:
    if settings.webhook_token is None:
        return
    expected = settings.webhook_token.get_secret_value().encode()
    received = credentials.credentials.encode() if credentials else b""
    # compare_digest always takes the same time, so an attacker learns nothing from it
    if not secrets.compare_digest(received, expected):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid webhook token")


router = APIRouter(prefix="/webhooks", tags=["webhooks"], dependencies=[Depends(check_token)])


@router.post("/alerts")
def receive_alerts(payload: AlertWebhook, service: ServiceDep) -> WebhookResult:
    """Receive alerts from SigNoz, or any tool that uses the Alertmanager format."""
    incidents = [service.handle_alert(alert) for alert in payload.alerts]
    return WebhookResult(incident_ids=[incident.id for incident in incidents if incident])
