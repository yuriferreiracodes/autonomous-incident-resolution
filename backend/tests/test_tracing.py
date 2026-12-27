import pytest
from fastapi.testclient import TestClient
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode

from app import main
from app.config import Settings
from app.tracing import build_tracer_provider


@pytest.fixture(scope="module")
def traced(tmp_path_factory):
    """One app for the whole file: OpenTelemetry accepts only one global provider."""
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    settings = Settings(
        data_dir=tmp_path_factory.mktemp("data"),
        anthropic_api_key=None,
        github_token=None,
        github_repository=None,
        webhook_token=None,
        otel_exporter_otlp_endpoint=None,
    )
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(main, "build_tracer_provider", lambda settings: provider)
        app = main.create_app(settings)
    with TestClient(app) as client:
        yield client, exporter


@pytest.fixture
def client(traced):
    traced[1].clear()
    return traced[0]


@pytest.fixture
def spans(traced):
    return lambda: {span.name: span for span in traced[1].get_finished_spans()}


ORDER = {"product_id": 1, "customer": "member", "payment": "card"}


def test_an_order_is_one_trace_with_its_steps(client, spans):
    assert client.post("/shop/orders", json=ORDER).status_code == 200

    found = spans()
    assert set(found) == {"POST /shop/orders", "charge", "send_receipt"}
    request = found["POST /shop/orders"]
    assert found["charge"].parent.span_id == request.context.span_id
    assert found["send_receipt"].parent.span_id == request.context.span_id


def test_a_failed_order_shows_the_error_and_the_incident(client, spans):
    response = client.post("/shop/orders", json=ORDER | {"payment": "gift_card"})

    found = spans()
    assert found["charge"].status.status_code == StatusCode.ERROR
    assert found["charge"].events[0].attributes["exception.type"] == "TimeoutError"
    request = found["POST /shop/orders"]
    assert request.status.status_code == StatusCode.ERROR
    assert request.attributes["app.request_id"] == response.headers["X-Request-ID"]
    assert request.attributes["app.incident_id"] == response.json()["incident_id"]


def test_the_analysis_has_its_own_span(client, spans):
    incident_id = client.post("/errors/division").json()["incident_id"]
    client.post(f"/incidents/{incident_id}/analyze")

    assert spans()["analyze_incident"].attributes["app.incident_id"] == incident_id


def test_polling_makes_no_traces(client, spans):
    for path in ("/health", "/config", "/incidents"):
        assert client.get(path).status_code == 200

    assert spans() == {}


def test_tracing_is_off_without_an_endpoint(settings):
    assert build_tracer_provider(settings) is None
