import httpx
import pytest
from fastapi.testclient import TestClient

from app.analyzers import AnalysisError
from app.github import GitHubClient, GitHubError
from app.main import create_app
from app.repository import IncidentRepository
from app.schemas import IncidentStatus, IssueDraft


class FakeGitHub:
    def __init__(self, failures: int = 0):
        self.failures = failures
        self.issues: list[IssueDraft] = []

    def create_issue(self, draft: IssueDraft) -> str:
        if self.failures:
            self.failures -= 1
            raise GitHubError("GitHub answered with 503.")
        self.issues.append(draft)
        return "https://github.com/ada/demo/issues/1"


def use_github(client, github):
    client.app.state.service._workflow._github = github
    return github


def analyze(client, incident_id):
    # TestClient waits for the background task
    response = client.post(f"/incidents/{incident_id}/analyze")
    assert response.status_code == 202
    assert response.json()["status"] == "analyzing"
    return client.get(f"/incidents/{incident_id}").json()


def decide(client, incident_id, approved):
    return client.post(f"/incidents/{incident_id}/decision", json={"approved": approved})


def test_approval_creates_the_issue_that_the_human_saw(client, incident_id):
    github = use_github(client, FakeGitHub())

    incident = analyze(client, incident_id)
    assert incident["status"] == "awaiting_approval"
    assert incident["analyzed_by"] == "rules (no AI)"
    assert github.issues == []  # nothing before the approval

    approved = decide(client, incident_id, True).json()
    assert approved["status"] == "approved"
    assert approved["issue_url"] == "https://github.com/ada/demo/issues/1"
    assert [issue.model_dump() for issue in github.issues] == [incident["issue_draft"]]

    # A second approval must not create a second issue
    assert decide(client, incident_id, True).status_code == 409
    assert len(github.issues) == 1


def test_rejection_creates_nothing_and_allows_a_new_analysis(client, incident_id):
    github = use_github(client, FakeGitHub())
    analyze(client, incident_id)

    assert decide(client, incident_id, False).json()["status"] == "rejected"
    assert github.issues == []
    assert analyze(client, incident_id)["status"] == "awaiting_approval"


def test_github_failure_asks_the_human_again(client, incident_id):
    github = use_github(client, FakeGitHub(failures=1))
    analyze(client, incident_id)

    failed = decide(client, incident_id, True).json()
    assert failed["status"] == "awaiting_approval"
    assert failed["error"] == "GitHub answered with 503."

    retried = decide(client, incident_id, True).json()
    assert retried["status"] == "approved"
    assert retried["error"] is None
    assert len(github.issues) == 1


def test_approval_without_github_is_a_dry_run(client, incident_id):
    analyze(client, incident_id)

    approved = decide(client, incident_id, True).json()

    assert approved["status"] == "approved"
    assert approved["issue_url"] is None


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (AnalysisError("Anthropic refused the API key."), "Anthropic refused the API key."),
        (RuntimeError("private detail"), "Unexpected error. See the logs."),
    ],
)
def test_failed_analysis_is_visible_and_can_be_retried(
    client, incident_id, monkeypatch, error, message
):
    def fail(incident):
        raise error

    analyzer = client.app.state.service._workflow.analyzer
    with monkeypatch.context() as patch:
        patch.setattr(analyzer, "analyze", fail)
        incident = analyze(client, incident_id)

    assert incident["status"] == "failed"
    assert incident["error"] == message
    assert analyze(client, incident_id)["status"] == "awaiting_approval"


def test_approval_works_after_a_restart(settings):
    with TestClient(create_app(settings)) as client:
        incident_id = client.post("/errors/division").json()["incident_id"]
        analyze(client, incident_id)

    with TestClient(create_app(settings)) as client:
        github = use_github(client, FakeGitHub())
        assert decide(client, incident_id, True).json()["status"] == "approved"
        assert len(github.issues) == 1


def test_interrupted_analysis_fails_at_startup(settings):
    with TestClient(create_app(settings)) as client:
        incident_id = client.post("/errors/division").json()["incident_id"]
    IncidentRepository(settings.data_dir / "incidents.db").transition(
        incident_id, allowed={IncidentStatus.OPEN}, to=IncidentStatus.ANALYZING
    )

    with TestClient(create_app(settings)) as client:
        incident = client.get(f"/incidents/{incident_id}").json()

    assert incident["status"] == "failed"
    assert incident["error"] == "The app stopped during the analysis."


def test_error_after_resolve_opens_a_new_incident(client, incident_id):
    assert client.post(f"/incidents/{incident_id}/resolve").json()["status"] == "resolved"

    assert client.post("/errors/division").json()["incident_id"] != incident_id


def test_invalid_requests(client, incident_id):
    assert client.get("/incidents/999").status_code == 404
    assert client.post("/incidents/999/analyze").status_code == 404
    assert decide(client, incident_id, True).status_code == 409


def test_github_client_sends_the_draft():
    def answer(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://api.github.com/repos/ada/demo/issues"
        assert request.headers["Authorization"] == "Bearer secret"
        return httpx.Response(201, json={"html_url": "https://github.com/ada/demo/issues/7"})

    github = GitHubClient("secret", "ada/demo", httpx.MockTransport(answer))

    assert github.create_issue(IssueDraft(title="a", body="b")).endswith("/issues/7")


def test_github_client_reports_errors():
    transport = httpx.MockTransport(lambda request: httpx.Response(404))

    with pytest.raises(GitHubError, match="404"):
        GitHubClient("secret", "ada/demo", transport).create_issue(IssueDraft(title="a", body="b"))
