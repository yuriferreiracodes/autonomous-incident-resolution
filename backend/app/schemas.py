from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class IncidentStatus(StrEnum):
    OPEN = "open"
    ANALYZING = "analyzing"
    AWAITING_APPROVAL = "awaiting_approval"
    CREATING_ISSUE = "creating_issue"
    APPROVED = "approved"
    REJECTED = "rejected"
    FAILED = "failed"
    RESOLVED = "resolved"


class Analysis(BaseModel):
    """The answer that we ask the AI for."""

    summary: str = Field(description="One short sentence that says what broke")
    root_cause: str = Field(description="Why it broke, based only on the evidence")
    fix_plan: list[str] = Field(description="Small, ordered steps to fix the problem")
    confidence: Literal["low", "medium", "high"]


class IssueDraft(BaseModel):
    title: str
    body: str


class Evidence(BaseModel):
    """What we know about the error."""

    traceback: str | None = None
    location: str | None = None
    source_code: str | None = None
    logs: list[dict] = []
    alert: dict | None = None


class NewIncident(BaseModel):
    source: Literal["app", "webhook"]
    fingerprint: str
    title: str
    message: str
    evidence: Evidence


class Incident(NewIncident):
    id: int
    status: IncidentStatus
    occurrences: int
    first_seen: datetime
    last_seen: datetime
    analysis: Analysis | None = None
    analyzed_by: str | None = None
    issue_draft: IssueDraft | None = None
    issue_url: str | None = None
    error: str | None = None
    thread_id: str | None = Field(default=None, exclude=True)


class Decision(BaseModel):
    approved: bool


class AlertPayload(BaseModel):
    status: Literal["firing", "resolved"]
    labels: dict[str, str] = {}
    annotations: dict[str, str] = {}
    fingerprint: str | None = None


class AlertWebhook(BaseModel):
    """The Alertmanager format. SigNoz uses the same one."""

    alerts: list[AlertPayload]


class WebhookResult(BaseModel):
    incident_ids: list[int]


class AppConfig(BaseModel):
    analyzer: str
    github_repository: str | None
