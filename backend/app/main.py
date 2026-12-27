import logging
import sqlite3
import time
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from langgraph.checkpoint.sqlite import SqliteSaver
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider

from app.analyzers import build_analyzer
from app.config import Settings
from app.dependencies import SettingsDep
from app.evidence import incident_from_exception
from app.github import build_github
from app.logging_config import configure_logging, request_id_var
from app.repository import IncidentRepository
from app.routers import errors, incidents, shop, webhooks
from app.schemas import AppConfig
from app.service import IncidentNotFound, IncidentService, InvalidTransition
from app.tracing import build_tracer_provider, enable_tracing
from app.workflow import IncidentWorkflow

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once: before `yield` at startup, after it at shutdown."""
    settings: Settings = app.state.settings
    settings.data_dir.mkdir(parents=True, exist_ok=True)

    repository = IncidentRepository(settings.data_dir / "incidents.db")
    repository.fail_interrupted()

    # SqliteSaver has its own lock, so many threads can share this connection
    connection = sqlite3.connect(settings.data_dir / "checkpoints.db", check_same_thread=False)
    workflow = IncidentWorkflow(
        build_analyzer(settings), build_github(settings), SqliteSaver(connection)
    )
    app.state.service = IncidentService(repository, workflow)
    try:
        yield
    finally:
        connection.close()
        if app.state.tracer_provider:
            app.state.tracer_provider.shutdown()  # Sends the last spans


async def handle_request(request: Request, call_next):
    """Give each request an ID, log it, and turn unexpected errors into incidents."""
    request_id = uuid4().hex
    request_id_var.set(request_id)
    span = trace.get_current_span()
    span.set_attribute("app.request_id", request_id)
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as exc:
        logger.exception("Unhandled error")
        incident_id = await record_incident(request, exc, request_id)
        if incident_id is not None:
            span.set_attribute("app.incident_id", incident_id)
        response = JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "request_id": request_id,
                "incident_id": incident_id,
            },
        )
    response.headers["X-Request-ID"] = request_id
    logger.info(
        "Request finished",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": round((time.perf_counter() - start) * 1000, 1),
        },
    )
    return response


async def record_incident(request: Request, exc: Exception, request_id: str) -> int | None:
    try:
        new = incident_from_exception(exc, request.method, request.url.path, request_id)
        # SQLite blocks, so keep it out of the event loop
        incident = await run_in_threadpool(request.app.state.service.record, new)
        return incident.id
    except Exception:
        # The client must still get the 500 response with the request ID
        logger.exception("Could not record the incident")
        return None


def create_app(
    settings: Settings | None = None, tracer_provider: TracerProvider | None = None
) -> FastAPI:
    """Uvicorn calls this without arguments. Tests pass their own."""
    configure_logging()
    settings = settings or Settings()
    tracer_provider = tracer_provider or build_tracer_provider(settings)
    app = FastAPI(title="Autonomous Incident Resolution", lifespan=lifespan)
    app.state.settings = settings
    app.state.tracer_provider = tracer_provider
    app.middleware("http")(handle_request)
    if tracer_provider:
        enable_tracing(app, tracer_provider)

    @app.exception_handler(IncidentNotFound)
    def not_found(request: Request, exc: IncidentNotFound):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(InvalidTransition)
    def conflict(request: Request, exc: InvalidTransition):
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.get("/health")
    def get_health():
        return {"status": "ok"}

    @app.get("/config")
    def get_config(settings: SettingsDep) -> AppConfig:
        """Tell the dashboard what is connected. Never return secrets here."""
        github_ready = settings.github_token and settings.github_repository
        return AppConfig(
            analyzer=app.state.service.analyzer_name,
            github_repository=settings.github_repository if github_ready else None,
        )

    app.include_router(errors.router)
    app.include_router(incidents.router)
    app.include_router(shop.router)
    app.include_router(webhooks.router)
    return app
