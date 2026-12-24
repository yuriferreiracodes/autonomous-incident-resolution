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

- [ ] 1. **Backend**: REST endpoints and error handling
- [ ] 2. **Frontend**: dashboard and buttons to create errors
- [ ] 3. **Observability**: logs, traces, and metrics in SigNoz
- [ ] 4. **Incident detection**: alerts and webhook
- [ ] 5. **AI agent**: read logs and find the root cause
- [ ] 6. **Agentic workflow**: state, tool calling, and human approval
- [ ] 7. **GitHub**: create issues and pull requests
- [ ] 8. **Self-healing**: fix, test, and check the recovery
- [ ] 9. **Production**: AI evals, security, and resilience

## First PR

- [x] Start the FastAPI project
- [x] Create `GET /health`
- [x] Create an endpoint that raises an error
- [ ] Add structured logs
- [ ] Write tests with Pytest

No AI inside the app in this step.

## Run

```bash
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend: http://localhost:8000/docs
- Tests: `docker compose exec backend pytest`
