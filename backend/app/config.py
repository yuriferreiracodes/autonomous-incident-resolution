from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """App settings. Each field is read from an environment variable with the same name."""

    data_dir: Path = Path("data")

    # Without a key, a small rule-based analyzer is used
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = "claude-opus-5-6"

    # Without both values, approving an incident does not create a GitHub issue
    github_token: SecretStr | None = None
    github_repository: str | None = None  # "owner/name"

    # Without a token, the webhook accepts every request
    webhook_token: SecretStr | None = None

    # Without an endpoint, no traces are sent. Example: http://jaeger:4318
    otel_exporter_otlp_endpoint: str | None = None

    @field_validator("*", mode="before")
    @classmethod
    def empty_means_default(cls, value, info):
        """`KEY=` in the .env file gives an empty string. Treat it as not set."""
        if value == "":
            return cls.model_fields[info.field_name].default
        return value
