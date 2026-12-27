from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.config import Settings

# The dashboard calls these all the time. They would hide the useful traces.
EXCLUDED_URLS = "health$,config$,incidents$"


def build_tracer_provider(settings: Settings) -> TracerProvider | None:
    """Without an endpoint, tracing is off and the spans in the code do nothing."""
    if not settings.otel_exporter_otlp_endpoint:
        return None
    endpoint = settings.otel_exporter_otlp_endpoint.rstrip("/")
    provider = TracerProvider(resource=Resource.create({SERVICE_NAME: "coffee-shop-api"}))
    # Sends the spans in groups, from another thread, so requests do not wait
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(f"{endpoint}/v1/traces")))
    return provider


def enable_tracing(app: FastAPI, provider: TracerProvider) -> None:
    """Create one span for each request, and turn on the spans in the code."""
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(
        app,
        tracer_provider=provider,
        excluded_urls=EXCLUDED_URLS,
        # Without this, each request also gets small "http send" spans
        exclude_spans=["receive", "send"],
    )
