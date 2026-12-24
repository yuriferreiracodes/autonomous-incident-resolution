# Architecture

This is the plan. Only the Docker setup, an empty Vue app, and the first API endpoints exist.

## Main flow

```mermaid
flowchart TD
    UI[Vue dashboard] -->|create an error| API[FastAPI]
    API -->|OpenTelemetry| SIG[SigNoz]
    SIG -->|alert webhook| AG[AI agent - LangGraph]
    AG -->|read logs| SIG
    AG -->|root cause and fix plan| HU{Human approves?}
    HU -->|yes| GH[GitHub issue and PR]
    HU -->|no| END[Stop]
    GH --> T[Run tests]
    T --> R[Check recovery]
```

## Parts

| Part | Job |
| --- | --- |
| Vue | Show incidents and create test errors |
| FastAPI | Run the API and receive the alert webhook |
| OpenTelemetry | Collect logs, traces, and metrics |
| SigNoz | Store the data and send alerts |
| LangGraph | Control the agent steps and state |
| GitHub | Keep the issues and pull requests |

## Decisions

| Decision | Why | Trade-off |
| --- | --- | --- |
| FastAPI | Simple, typed, good for APIs | Fewer built-in features than Django |
| OpenTelemetry | Open standard, not tied to one tool | More setup |
| SigNoz | Logs, traces, and metrics in one place | Uses more memory on the local machine |
| LangGraph | State and human approval | More to learn than a simple loop |
| Human approval | The AI can be wrong | Slower fixes |

## Open questions

- Which LLM will we use?
- Which database will store the incidents?
- Will the agent run inside the API or as a separate service?
