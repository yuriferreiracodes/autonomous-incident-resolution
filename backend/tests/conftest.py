from collections.abc import Callable
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture(scope="session")
def make_settings() -> Callable[[Path], Settings]:
    # Set every secret here, so tests never use real keys from the environment
    return lambda data_dir: Settings(
        data_dir=data_dir,
        anthropic_api_key=None,
        github_token=None,
        github_repository=None,
        webhook_token=None,
        otel_exporter_otlp_endpoint=None,
    )


@pytest.fixture
def settings(make_settings, tmp_path) -> Settings:
    return make_settings(tmp_path)


@pytest.fixture
def client(settings):
    # `with` runs the lifespan: startup and shutdown
    with TestClient(create_app(settings)) as client:
        yield client


@pytest.fixture
def incident_id(client) -> int:
    return client.post("/errors/division").json()["incident_id"]
