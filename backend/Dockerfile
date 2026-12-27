FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

WORKDIR /code

# Dependencies first: this layer is cached until they change
COPY pyproject.toml uv.lock ./
RUN uv sync --locked

COPY . .

ENV PATH="/code/.venv/bin:$PATH"

CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--reload", "--reload-dir", "app"]
