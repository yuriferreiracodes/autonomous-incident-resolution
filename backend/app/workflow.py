from typing import TypedDict

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from app.analyzers import Analyzer
from app.github import GitHubClient, GitHubError, draft_issue
from app.schemas import Analysis, Incident, IssueDraft


class WorkflowState(TypedDict, total=False):
    """The memory of one run. Plain dicts, so LangGraph can save it as JSON."""

    incident: dict
    analysis: dict
    issue_draft: dict
    approved: bool
    issue_url: str | None
    error: str | None


class IncidentWorkflow:
    """analyze -> human_review -> create_issue

    LangGraph saves the state after each step. The graph can wait for a human for days,
    and continue after the app restarts.
    """

    def __init__(
        self, analyzer: Analyzer, github: GitHubClient | None, checkpointer: BaseCheckpointSaver
    ):
        self.analyzer = analyzer
        self._github = github

        graph = StateGraph(WorkflowState)
        graph.add_node("analyze", self._analyze)
        graph.add_node("human_review", self._human_review)
        graph.add_node("create_issue", self._create_issue)
        graph.add_edge(START, "analyze")
        graph.add_edge("analyze", "human_review")
        graph.add_conditional_edges(
            "human_review", lambda state: "create_issue" if state["approved"] else END
        )
        # If GitHub fails, ask the human again
        graph.add_conditional_edges(
            "create_issue", lambda state: "human_review" if state["error"] else END
        )
        self._graph = graph.compile(checkpointer=checkpointer)

    def start(self, incident: Incident, thread_id: str) -> tuple[Analysis, IssueDraft]:
        """Analyze the incident and stop before the human review."""
        state = self._graph.invoke(
            {"incident": incident.model_dump(mode="json")}, self._config(thread_id)
        )
        return (
            Analysis.model_validate(state["analysis"]),
            IssueDraft.model_validate(state["issue_draft"]),
        )

    def resume(self, thread_id: str, approved: bool) -> WorkflowState:
        """Continue from the saved state with the answer of the human."""
        return self._graph.invoke(Command(resume=approved), self._config(thread_id))

    @staticmethod
    def _config(thread_id: str) -> dict:
        return {"configurable": {"thread_id": thread_id}}

    def _analyze(self, state: WorkflowState) -> WorkflowState:
        incident = Incident.model_validate(state["incident"])
        analysis = self.analyzer.analyze(incident)
        draft = draft_issue(incident, analysis, self.analyzer.name)
        return {"analysis": analysis.model_dump(), "issue_draft": draft.model_dump()}

    def _human_review(self, state: WorkflowState) -> WorkflowState:
        # interrupt() stops the graph here. It returns the value given to resume().
        return {"approved": interrupt(state["issue_draft"]), "error": None}

    def _create_issue(self, state: WorkflowState) -> WorkflowState:
        if self._github is None:
            return {"issue_url": None, "error": None}
        try:
            url = self._github.create_issue(IssueDraft.model_validate(state["issue_draft"]))
        except GitHubError as exc:
            return {"error": str(exc)}
        return {"issue_url": url, "error": None}
