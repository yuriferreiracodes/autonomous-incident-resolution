import json

import anthropic
import httpx2
import pytest

from app.analyzers import AnalysisError, ClaudeAnalyzer, RuleBasedAnalyzer, build_analyzer
from app.config import Settings
from app.evidence import incident_from_alert, redact
from app.repository import IncidentRepository
from app.schemas import AlertPayload

ANSWER = {
    "summary": "The average endpoint fails",
    "root_cause": "count is zero",
    "fix_plan": ["Check for zero"],
    "confidence": "high",
}


@pytest.fixture
def incident(tmp_path):
    alert = AlertPayload(status="firing", labels={"alertname": "HighErrorRate"})
    return IncidentRepository(tmp_path / "test.db").record(incident_from_alert(alert))


def claude(answer):
    """The real SDK with a fake network, so we also test the request format."""
    client = anthropic.Anthropic(
        api_key="test",
        max_retries=0,
        http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(answer)),
    )
    return ClaudeAnalyzer("test", "claude-opus-5-6", client)


def message(text, stop_reason="end_turn"):
    return httpx2.Response(
        200,
        json={
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": "claude-opus-5-6",
            "content": [{"type": "text", "text": text}] if text else [],
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        },
    )


def test_claude_returns_an_analysis(incident):
    def answer(request):
        body = json.loads(request.content)
        assert body["output_config"]["format"]["type"] == "json_schema"
        assert body["output_config"]["effort"] == "medium"
        assert "HighErrorRate" in body["messages"][0]["content"]
        return message(json.dumps(ANSWER))

    assert claude(answer).analyze(incident).model_dump() == ANSWER


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        (httpx2.Response(401, json={}), "API key"),
        (httpx2.Response(429, json={}), "rate limit"),
        (httpx2.Response(500, json={}), "500"),
        (message("", "refusal"), "refusal"),
        (message('{"summary": "cut', "max_tokens"), "expected format"),
    ],
)
def test_claude_errors_are_clear(incident, response, expected):
    with pytest.raises(AnalysisError, match=expected):
        claude(lambda request: response).analyze(incident)


def test_rules_admit_when_they_do_not_know(incident):
    assert RuleBasedAnalyzer().analyze(incident).confidence == "low"


def test_the_api_key_selects_the_analyzer(settings):
    assert isinstance(build_analyzer(settings), RuleBasedAnalyzer)
    # An empty value in .env means "not set"
    assert isinstance(build_analyzer(Settings(anthropic_api_key="")), RuleBasedAnalyzer)
    assert isinstance(build_analyzer(Settings(anthropic_api_key="key")), ClaudeAnalyzer)


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ("password=hunter2 failed", "hunter2"),
        ('{"api_key": "abc123"}', "abc123"),
        ("Authorization: Bearer abcdefgh123", "abcdefgh123"),
        ("mysql://root:hunter2@db/app", "hunter2"),
        ("key sk-ant-abcdefgh1234", "abcdefgh1234"),
    ],
)
def test_secrets_are_redacted(text, secret):
    assert secret not in redact(text)
    assert "[REDACTED]" in redact(text)


def test_normal_text_is_not_redacted():
    assert redact("KeyError: 'email' at line 10") == "KeyError: 'email' at line 10"
