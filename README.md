# Autonomous Incident Resolution

An app that catches its own errors, explains the root cause with AI, and opens a GitHub issue after a human approves it. React + FastAPI + LangGraph.

```
Error or alert → incident → AI analysis → human approval → GitHub issue
```

## Features

- **Error detection**: an unhandled exception becomes an incident with its traceback, source code, and request logs. Repeated errors are counted, not duplicated.
- **Demo shop**: a small coffee shop with real bugs. Use it like a customer, and each crash becomes an incident.
- **Alert webhook**: accepts alerts in the Alertmanager format.
- **Root cause analysis**: Claude returns a typed root cause, fix plan, and confidence level. Without an API key, simple rules replace the AI.
- **Human approval**: you see the exact issue text before it is sent. The workflow state survives a restart.
- **Structured logs**: JSON, with one ID per request.
- **Traces**: OpenTelemetry records the steps of each request. Jaeger shows them.

## Stack

| Area | Tools |
| --- | --- |
| Backend | Python 3.13, FastAPI, Pydantic, SQLite |
| Frontend | React, TypeScript, Vite |
| AI | Claude, LangGraph |
| Observability | OpenTelemetry, Jaeger |
| Tooling | Docker, uv, Pytest |

## Quick start

You need Docker. No API keys are required.

```bash
docker compose up --build
```

- Dashboard: http://localhost:5173
- Demo shop: http://localhost:5173/#/shop
- API docs: http://localhost:8000/docs
- Traces (Jaeger): http://localhost:16686

Open the demo shop and try to break it: for example, buy as **Guest**. Follow the link to the incident, click **Analyze**, then **Approve** or **Reject**.

To see the steps of an order, open Jaeger, choose the service `coffee-shop-api`, and click **Find Traces**.

The dashboard also has buttons that create a test error with one click.

To send an alert from outside:

```bash
curl -X POST http://localhost:8000/webhooks/alerts \
  -H 'Content-Type: application/json' \
  -d '{"alerts": [{"status": "firing", "labels": {"alertname": "HighErrorRate"}, "annotations": {"summary": "5xx rate is above 5%"}}]}'
```

Send it again with `"status": "resolved"` to close the incident.

## Configuration

Every value is optional. Run `cp .env.example .env`, fill it in, then run `docker compose up -d`.

| Variable | Without it |
| --- | --- |
| `ANTHROPIC_API_KEY` | Simple rules analyze the incidents |
| `ANTHROPIC_MODEL` | Uses `claude-opus-5-6` |
| `GITHUB_TOKEN`, `GITHUB_REPOSITORY` | Approving is a dry run: no issue is created |
| `WEBHOOK_TOKEN` | The webhook accepts every request |

With an Anthropic key, the evidence (code, logs, and traceback) is sent to Anthropic. Issues in a public repository are public.

## Tests

```bash
docker compose exec backend pytest        # never calls Claude or GitHub
docker compose exec frontend npm run build
```

## Limits

- The API has no login, so Docker opens the ports only on `127.0.0.1`.
- The app opens issues. It does not change code yet.

## Roadmap

- [x] Backend, dashboard, and error detection
- [x] Alert webhook
- [x] AI analysis with human approval
- [x] GitHub issues
- [x] OpenTelemetry traces with Jaeger
- [ ] Metrics and alerts with SigNoz
- [ ] Tools for the agent, so it can ask for more data
- [ ] Automatic fixes with pull requests and recovery checks
- [ ] AI evals and login

See [ARCHITECTURE.md](ARCHITECTURE.md) for the design, the decisions, and their trade-offs.

This is a personal project to learn Python and AI engineering.
