# ShopWave Workflow Deep Dive

This document explains the internal execution workflow in detail, from startup to final ticket resolution and audit logging.

## 1) End-to-End Workflow Diagram
```mermaid
sequenceDiagram
    participant User as User / UI
    participant API as FastAPI
    participant Seed as Seeder
    participant Res as Resolver
    participant Cls as Classifier
    participant LLM as Gemini Client
    participant RL as ReAct Loop
    participant Tools as Tool Registry
    participant DB as MongoDB
    participant Audit as Audit Logger

    User->>API: Start server / call endpoint
    API->>Seed: seed_all()
    Seed->>DB: load data collections

    User->>API: Process ticket(s)
    API->>Res: resolve_ticket(ticket)
    Res->>Cls: classify_ticket(ticket)
    Cls->>LLM: generate_json(prompt)
    LLM-->>Cls: category/urgency/resolvability
    Cls-->>Res: classification

    loop max_react_steps
        Res->>RL: process_ticket(...)
        RL->>LLM: propose next action (JSON)
        LLM-->>RL: action + input + confidence
        RL->>Tools: execute action
        Tools->>DB: read/write domain data
        DB-->>Tools: result
        Tools-->>RL: observation
    end

    RL-->>Res: final_action + summary + steps
    Res->>Audit: persist execution trail
    Audit->>DB: insert audit_logs
    Audit-->>API: final ticket result
    API-->>User: response
```

## 2) Service Structure Diagram
```mermaid
flowchart TD
    A[api_server.py] --> B[agent/resolver.py]
    B --> C[agent/context_builder.py]
    B --> D[agent/classifier.py]
    B --> E[agent/react_loop.py]
    D --> F[llm/gemini_client.py]
    E --> F
    E --> G[tools/registry.py]
    G --> H[tools/*]
    H --> I[db/repository.py]
    I --> J[db/mongo_client.py]
    A --> K[db/seeder.py]
    B --> L[audit/logger.py]
    L --> M[(MongoDB: audit_logs)]
    L --> N[audit_log.json]
```

## 3) Startup Phase
- `config/settings.py` loads `.env` using `dotenv`.
- FastAPI app initializes shared components:
  - `AuditLogger`
  - `GeminiClient` with concurrency semaphore
  - worker semaphore for bounded parallel ticket processing
- `startup` event invokes `seed_all(max_retries=3)`:
  - pings Mongo
  - truncates and reloads core collections from `data/*.json`

## 4) Ticket Processing Phase

### Step A: Intake
- Triggered via:
  - `POST /api/tickets/{ticket_id}/process` (single)
  - `POST /api/process-all` (concurrent batch)

### Step B: Context normalization
- `build_ticket_context(...)` prepares normalized ticket payload.
- Handles compatibility fields like `customer_email`/`body`.

### Step C: Classification
- `classify_ticket(...)` builds LLM prompt and asks Gemini for:
  - `category`
  - `urgency`
  - `resolvability`
- If LLM fails or omits fields, a heuristic fallback fills required values.

### Step D: ReAct loop
- `process_ticket(...)` runs iterative Reason -> Act -> Observe.
- On each step:
  - Gemini suggests action and input in JSON
  - action is validated against `TOOL_REGISTRY`
  - tool executes and returns observation
  - history is appended to trace
- Loop ends when:
  - model marks final resolution (minimum depth applied), or
  - forced escalation policy triggers, or
  - max step count reached

### Step E: Finalization
- If action indicates reply/refund but tool was not actually invoked, resolver finalizes by explicitly invoking the missing tool.
- Refund path is guardrailed by eligibility rules and auto-approve limits.
- Failure in guarded actions can downgrade to forced escalation.

## 5) Guardrails and Policy Controls
- Confidence threshold controls auto-escalation behavior.
- Policy keywords/signals can force escalation.
- Refund flow is constrained to prevent unsafe direct refund actions.
- Tool failures are handled with retries and conservative fallback outcomes.

## 6) Persistence and Audit
- `audit/logger.py` stores:
  - per-step tool inputs/outputs
  - success/failure flags
  - final action and summary
  - processing time and confidence
- Audit is written to:
  - Mongo collection: `audit_logs`
  - JSON file: `audit_log.json`
- Unrecoverable processing failures are added to dead-letter logs.

## 7) Operational Modes

### API + Web mode
- Start: `python api_server.py`
- Web console: `http://localhost:8000`

### CLI batch mode
- Start: `python main.py`
- Runs seed + concurrent processing + audit flush.

## 8) Practical Request Lifecycle Example
1. User clicks "Process ticket" in web UI.
2. API loads ticket from Mongo.
3. Resolver classifies ticket.
4. ReAct loop calls `get_customer` and `get_order`.
5. Ticket requests refund -> `check_refund_eligibility`.
6. If eligible + policy-safe -> `issue_refund`; else escalate.
7. `send_reply` or `escalate` final message path executes.
8. Full trace appears in `audit_logs` and `audit_log.json`.

## 9) Repository Structure (Reference)
```text
agent/        -> Orchestration, prompts, ReAct, classification
audit/        -> Audit schemas and logging
config/       -> Runtime settings and env variables
data/         -> JSON source datasets
db/           -> Mongo client, repository abstraction, seed logic
llm/          -> Gemini integration and JSON extraction
tools/        -> Business actions used by ReAct loop
web/          -> Browser UI assets
api_server.py -> FastAPI app and routes
main.py       -> CLI batch runner
```

