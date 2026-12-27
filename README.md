# Autonomous Incident Resolution

An app that finds, explains, and fixes its own errors with AI. A human approves each fix.

## Goal

Learn Python and AI Engineering. I write the code. AI is my mentor and reviewer.

## Stack

| Area | Tools |
| --- | --- |
| Backend | Python, FastAPI, Pydantic, Pytest |
| Frontend | Vue |
| Observability | Docker, OpenTelemetry, SigNoz |
| AI | LangGraph |
| Integration | GitHub |

## Roadmap

- [x] 1. **Backend**: REST endpoints and error handling
- [x] 2. **Frontend**: dashboard and buttons to create errors
- [ ] 3. **Observability**: logs, traces, and metrics in SigNoz (only JSON logs exist)
- [x] 4. **Incident detection**: alerts and webhook
- [x] 5. **AI agent**: read logs and find the root cause
- [ ] 6. **Agentic workflow**: state, tool calling, and human approval (tool calling is missing)
- [ ] 7. **GitHub**: create issues and pull requests (only issues exist)
- [ ] 8. **Self-healing**: fix, test, and check the recovery
- [ ] 9. **Production**: AI evals, security, and resilience

## Run

```bash
docker compose up --build
```

- Dashboard: http://localhost:5173
- API docs: http://localhost:8000/docs
- Tests: `docker compose exec backend pytest`

It works without any keys: simple rules replace the AI, and approving is a dry run.

## Connect Claude and GitHub

```bash
cp .env.example .env   # then fill in the values
docker compose up -d
```

- `ANTHROPIC_API_KEY`: Claude analyzes the incidents. The evidence is sent to Anthropic.
- `GITHUB_TOKEN` and `GITHUB_REPOSITORY`: an approved incident creates an issue. In a public
  repository, everyone can read it.

## Try it

1. Open the dashboard and click **Division by zero**.
2. Click **Analyze** and read the root cause and the issue draft.
3. Click **Approve** or **Reject**.

Send an alert, like SigNoz does:

```bash
curl -X POST http://localhost:8000/webhooks/alerts \
  -H 'Content-Type: application/json' \
  -d '{"alerts": [{"status": "firing", "labels": {"alertname": "HighErrorRate"}, "annotations": {"summary": "5xx rate is above 5%"}}]}'
```

Send it again with `"status": "resolved"` to close the incident.
