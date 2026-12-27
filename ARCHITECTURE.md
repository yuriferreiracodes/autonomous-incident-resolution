# Architecture

The MVP goes from an error to a GitHub issue, with a human approval in the middle.

## Main flow

```mermaid
flowchart TD
    UI[React dashboard] -->|create a test error| API[FastAPI]
    SHOP[Demo shop] -->|customer hits a bug| API
    API -->|unhandled exception| INC[(Incident)]
    EXT[SigNoz or Alertmanager] -->|alert webhook| INC
    INC -->|user clicks Analyze| AG[LangGraph: analyze]
    AG -->|root cause, fix plan, issue draft| HU{Human approves?}
    HU -->|yes| GH[Create GitHub issue]
    HU -->|no| END[Stop]
    GH -->|GitHub fails| HU
```

## Incident status

```mermaid
stateDiagram-v2
    [*] --> open
    open --> analyzing
    analyzing --> awaiting_approval
    analyzing --> failed
    awaiting_approval --> creating_issue: approve
    awaiting_approval --> rejected: reject
    creating_issue --> approved
    creating_issue --> awaiting_approval: GitHub error
    creating_issue --> failed: app stopped
    rejected --> analyzing
    failed --> analyzing
```

A user can resolve an incident in any status except `analyzing` and `creating_issue`.
A "resolved" alert does the same. If the error comes back later, it opens a new incident.

## Backend files

| File | Job |
| --- | --- |
| `main.py` | Build the app, give each request an ID, turn exceptions into incidents |
| `routers/` | HTTP endpoints only |
| `service.py` | Rules of the incident life cycle |
| `workflow.py` | LangGraph steps: analyze, human review, create issue |
| `analyzers.py` | Find the root cause with Claude, or with simple rules |
| `evidence.py` | Collect traceback, source code, and logs. Remove secrets |
| `github.py` | Write the issue draft and send it |
| `repository.py` | All the SQL |
| `tracing.py` | Set up OpenTelemetry and send traces |

## Decisions

| Decision | Why | Trade-off |
| --- | --- | --- |
| FastAPI | Simple, typed, good for APIs | Fewer built-in features than Django |
| LangGraph | Saves the state while it waits for a human | More to learn than a simple loop |
| Human approval | The AI can be wrong. The human sees the exact issue text | Slower fixes |
| SQLite | No extra service, and safe after a restart | One machine only |
| React with TypeScript | Common in AI products. The types show mistakes in the API data early | The types are a manual copy of `schemas.py` |
| Plain SQL, no ORM | Few queries, easy to read | We write migrations by hand later |
| Agent inside the API | One service to run and debug | Work stops if the API restarts. The incident becomes `failed` and can be retried |
| Claude with structured output | The answer always follows a Pydantic model | Costs money and needs a key |
| Rules without a key | Anyone can try the full flow for free | It knows only three errors |
| Analysis starts with a click | The user controls the AI cost | Not fully autonomous yet |
| Collect errors in the app first | The flow works without SigNoz, which uses a lot of memory | No metrics yet |
| OpenTelemetry with Jaeger | One small container with a UI. The code can send to SigNoz later, with a new endpoint | Only traces, and a restart deletes them |
| Demo shop inside the same app | The middleware catches its errors with no extra code | Less real than a separate service, so all the spans come from one service |

## Security

- The API has no login. Docker opens the ports only on `127.0.0.1`.
- Evidence is sent to Anthropic when a key is set. Common secret formats are removed first, but
  no filter finds everything.
- Traces stay in the local Jaeger. Error messages in traces are not redacted.
- Text in logs and alerts can try to trick the AI. The AI has no tools, and a human reads the
  draft before it leaves the app.

## Next steps

- Metrics and alerts with SigNoz. The webhook already accepts the Alertmanager format.
- Tools for the agent, so it can ask for more logs.
- Pull requests, tests, and recovery checks.
- Login and AI evals.
