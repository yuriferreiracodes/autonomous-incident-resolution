import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def settings(tmp_path) -> Settings:
    # Set every secret here, so tests never use real keys from the environment
    return Settings(
        data_dir=tmp_path,
        anthropic_api_key=None,
        github_token=None,
        github_repository=None,
        webhook_token=None,
    )


@pytest.fixture
def client(settings):
    # `with` runs the lifespan: startup and shutdown
    with TestClient(create_app(settings)) as client:
        yield client


@pytest.fixture
def incident_id(client) -> int:
    return client.post("/errors/division").json()["incident_id"]
