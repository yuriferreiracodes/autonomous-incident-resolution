from fastapi import APIRouter, BackgroundTasks, status

from app.dependencies import ServiceDep
from app.schemas import Decision, Incident

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("")
def list_incidents(service: ServiceDep) -> list[Incident]:
    return service.list()


@router.get("/{incident_id}")
def get_incident(incident_id: int, service: ServiceDep) -> Incident:
    return service.get(incident_id)


@router.post("/{incident_id}/analyze", status_code=status.HTTP_202_ACCEPTED)
def analyze_incident(
    incident_id: int, service: ServiceDep, background_tasks: BackgroundTasks
) -> Incident:
    """Start the analysis. Read the incident again to see the result."""
    incident = service.begin_analysis(incident_id)
    background_tasks.add_task(service.run_analysis, incident)
    return incident


@router.post("/{incident_id}/decision")
def decide_incident(incident_id: int, decision: Decision, service: ServiceDep) -> Incident:
    """Approve or reject the issue draft. Nothing is sent to GitHub before this."""
    return service.decide(incident_id, decision.approved)


@router.post("/{incident_id}/resolve")
def resolve_incident(incident_id: int, service: ServiceDep) -> Incident:
    return service.resolve(incident_id)
