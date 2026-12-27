import os

# Before the import of app.main, which builds an app with the settings of the environment.
# In Docker, that app would send test traces to Jaeger.
os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture
def settings(tmp_path) -> Settings:
    # Set every secret here, so tests never use real keys from the environment
    return Settings(
        data_dir=tmp_path,
        anthropic_api_key=None,
        github_token=None,
        github_repository=None,
        webhook_token=None,
        otel_exporter_otlp_endpoint=None,
    )


@pytest.fixture
def client(settings):
    # `with` runs the lifespan: startup and shutdown
    with TestClient(create_app(settings)) as client:
        yield client


@pytest.fixture
def incident_id(client) -> int:
    return client.post("/errors/division").json()["incident_id"]
