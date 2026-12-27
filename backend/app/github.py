import httpx

from app.config import Settings
from app.schemas import Analysis, Incident, IssueDraft


class GitHubError(Exception):
    """The issue was not created. The message is safe to show to the user."""


class GitHubClient:
    def __init__(self, token: str, repository: str, transport: httpx.BaseTransport | None = None):
        self._url = f"https://api.github.com/repos/{repository}/issues"
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
        }
        self._transport = transport

    def create_issue(self, draft: IssueDraft) -> str:
        try:
            with httpx.Client(transport=self._transport, timeout=15) as client:
                response = client.post(self._url, headers=self._headers, json=draft.model_dump())
            response.raise_for_status()
            return response.json()["html_url"]
        except httpx.HTTPStatusError as exc:
            raise GitHubError(f"GitHub answered with {exc.response.status_code}.") from exc
        except httpx.ConnectError as exc:
            raise GitHubError("Could not connect to GitHub.") from exc
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            # The request was sent, so GitHub may have created the issue
            raise GitHubError("No clear answer from GitHub. Check it before you retry.") from exc


def build_github(settings: Settings) -> GitHubClient | None:
    if settings.github_token and settings.github_repository:
        return GitHubClient(settings.github_token.get_secret_value(), settings.github_repository)
    return None


def draft_issue(incident: Incident, analysis: Analysis, analyzed_by: str) -> IssueDraft:
    """The human approves exactly this text."""
    steps = "\n".join(f"{number}. {step}" for number, step in enumerate(analysis.fix_plan, 1))
    body = f"""\
## Summary

{analysis.summary}

## Root cause

{analysis.root_cause}

Confidence: **{analysis.confidence}**

## Fix plan

{steps}

## Evidence

- Dashboard incident: {incident.id}
- Location: `{incident.evidence.location or "unknown"}`
"""
    if incident.evidence.traceback:
        body += f"\n~~~text\n{incident.evidence.traceback}\n~~~\n"
    body += f"\n---\nAnalyzed by {analyzed_by}. Approved by a human."
    return IssueDraft(title=f"[Incident] {incident.title}"[:200], body=body)
