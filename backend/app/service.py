import logging
from uuid import uuid4

from opentelemetry import trace

from app.analyzers import AnalysisError
from app.evidence import alert_fingerprint, incident_from_alert
from app.repository import IncidentRepository
from app.schemas import AlertPayload, Incident, IncidentStatus, NewIncident
from app.workflow import IncidentWorkflow

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

CAN_ANALYZE = {IncidentStatus.OPEN, IncidentStatus.REJECTED, IncidentStatus.FAILED}
# Not while the agent works: its result would arrive after the incident is closed
CAN_RESOLVE = CAN_ANALYZE | {IncidentStatus.AWAITING_APPROVAL, IncidentStatus.APPROVED}


class IncidentNotFound(Exception):
    pass


class InvalidTransition(Exception):
    pass


class IncidentService:
    """The rules of the incident life cycle."""

    def __init__(self, repository: IncidentRepository, workflow: IncidentWorkflow):
        self._repository = repository
        self._workflow = workflow

    @property
    def analyzer_name(self) -> str:
        return self._workflow.analyzer.name

    def list(self) -> list[Incident]:
        return self._repository.list()

    def get(self, incident_id: int) -> Incident:
        incident = self._repository.get(incident_id)
        if incident is None:
            raise IncidentNotFound(f"Incident {incident_id} does not exist.")
        return incident

    def record(self, new: NewIncident) -> Incident:
        incident = self._repository.record(new)
        logger.info("Incident recorded", extra={"incident_id": incident.id})
        return incident

    def handle_alert(self, alert: AlertPayload) -> Incident | None:
        if alert.status == "firing":
            return self.record(incident_from_alert(alert))

        incident = self._repository.find_active(alert_fingerprint(alert))
        if incident is None:
            return None
        resolved = self._repository.transition(
            incident.id, allowed=CAN_RESOLVE, to=IncidentStatus.RESOLVED
        )
        if resolved is None:
            logger.warning(
                "Alert recovered while the agent was working. Resolve the incident by hand.",
                extra={"incident_id": incident.id},
            )
        return resolved or incident

    def begin_analysis(self, incident_id: int) -> Incident:
        # A new thread for each try, so an old run never mixes with the new one
        return self._transition(
            incident_id,
            allowed=CAN_ANALYZE,
            to=IncidentStatus.ANALYZING,
            thread_id=uuid4().hex,
            analysis=None,
            analyzed_by=None,
            issue_draft=None,
            error=None,
        )

    def run_analysis(self, incident: Incident) -> None:
        """Slow with AI. It runs after the response is sent."""
        extra = {"incident_id": incident.id}
        try:
            with tracer.start_as_current_span(
                "analyze_incident",
                attributes={"app.incident_id": incident.id, "app.analyzer": self.analyzer_name},
            ):
                analysis, draft = self._workflow.start(incident, incident.thread_id)
        except Exception as exc:
            # Nobody is waiting for this call, so save the error where the user can see it
            logger.exception("Analysis failed", extra=extra)
            message = str(exc) if isinstance(exc, AnalysisError) else "Unexpected error. See the logs."
            self._transition(
                incident.id,
                allowed={IncidentStatus.ANALYZING},
                to=IncidentStatus.FAILED,
                error=message,
            )
            return
        self._transition(
            incident.id,
            allowed={IncidentStatus.ANALYZING},
            to=IncidentStatus.AWAITING_APPROVAL,
            analysis=analysis,
            analyzed_by=self.analyzer_name,
            issue_draft=draft,
        )
        logger.info("Analysis finished", extra=extra)

    def decide(self, incident_id: int, approved: bool) -> Incident:
        # Leave AWAITING_APPROVAL first: a double click must not create two issues
        incident = self._transition(
            incident_id,
            allowed={IncidentStatus.AWAITING_APPROVAL},
            to=IncidentStatus.CREATING_ISSUE if approved else IncidentStatus.REJECTED,
            error=None,
        )
        if not approved:
            self._workflow.resume(incident.thread_id, approved=False)
            return incident

        working = {IncidentStatus.CREATING_ISSUE}
        try:
            state = self._workflow.resume(incident.thread_id, approved=True)
        except Exception:
            self._transition(
                incident_id,
                allowed=working,
                to=IncidentStatus.FAILED,
                error="Unexpected error. Check GitHub before you retry.",
            )
            raise
        if state["error"]:
            return self._transition(
                incident_id,
                allowed=working,
                to=IncidentStatus.AWAITING_APPROVAL,
                error=state["error"],
            )
        return self._transition(
            incident_id, allowed=working, to=IncidentStatus.APPROVED, issue_url=state["issue_url"]
        )

    def resolve(self, incident_id: int) -> Incident:
        return self._transition(incident_id, allowed=CAN_RESOLVE, to=IncidentStatus.RESOLVED)

    def _transition(self, incident_id: int, **change) -> Incident:
        updated = self._repository.transition(incident_id, **change)
        if updated is None:
            current = self.get(incident_id)
            raise InvalidTransition(f"Not possible while the incident is '{current.status}'.")
        return updated
