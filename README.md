# ShopWave Autonomous Support Resolution Agent

Production-oriented autonomous customer-support ticket resolver for the ShopWave hackathon.
It combines FastAPI, MongoDB, Gemini, and a custom ReAct loop to classify tickets, call tools, enforce policy guardrails, and produce an auditable resolution trail.

## Installation

### Prerequisites
- Python `3.11+`
- MongoDB running locally (`mongodb://localhost:27017`) or via Docker
- Gemini API key

### 1) Clone repository
```bash
git clone <your-repo-url>
cd shopwave-agent
```

### 2) Create and activate virtual environment
**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3) Install dependencies
```bash
pip install -r requirements.txt
```

### 4) Configure environment variables
Create `.env` from sample:

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**macOS/Linux:**
```bash
cp .env.example .env
```

Set values in `.env`:
- `GEMINI_API_KEY=<your_key>`
- `MONGO_URI=mongodb://localhost:27017`

### 5) Start the app
```bash
python api_server.py
```

Open `http://localhost:8000`.

## Quick Start
1. Create env file: `cp .env.example .env`
2. Set:
   - `GEMINI_API_KEY=<your_key>`
   - `MONGO_URI=mongodb://localhost:27017`
3. Install dependencies: `pip install -r requirements.txt`
4. Start API + UI: `python api_server.py`
5. Open: `http://localhost:8000`

### Optional: CLI batch mode
- Process all tickets from terminal: `python main.py`

## System Structure Diagram
```mermaid
flowchart LR
    UI[Web Console / API Client] --> API[FastAPI Server]
    API --> Seeder[Seeder: db/seeder.py]
    API --> Resolver[Resolver: agent/resolver.py]
    Resolver --> Ctx[Context Builder]
    Resolver --> Classifier[Classifier]
    Resolver --> ReAct[ReAct Loop]
    Classifier --> LLM[Gemini Client]
    ReAct --> LLM
    ReAct --> Tools[Tool Registry]
    Tools --> DB[(MongoDB)]
    Resolver --> Audit[Audit Logger]
    Audit --> DB
    Audit --> File[audit_log.json]
```

For a deeper execution walkthrough, see [README_WORKFLOW.md](./README_WORKFLOW.md).

## Project Layout
```text
shopwave-agent/
|-- agent/                  # Orchestration, prompts, classifier, ReAct loop
|-- audit/                  # Audit schemas + logger
|-- config/                 # Runtime settings and env loading
|-- data/                   # Seed datasets (customers/orders/products/tickets/kb)
|-- db/                     # Mongo client, repository helpers, seeder
|-- llm/                    # Gemini wrapper with JSON/fallback handling
|-- tools/                  # Domain actions (refund, reply, escalation, fetchers)
|-- web/                    # Browser UI (HTML/CSS/JS)
|-- api_server.py           # FastAPI entrypoint
|-- main.py                 # CLI batch processor
|-- docker-compose.yml      # Mongo + agent services
`-- README_WORKFLOW.md      # Detailed workflow deep dive
```

## Core Runtime Flow
1. **Startup and seed**
   - `api_server.py` starts FastAPI and calls `seed_all(...)` on startup.
   - JSON files are loaded into Mongo collections: `customers`, `orders`, `products`, `tickets`, `knowledge_base`.
2. **Ticket intake**
   - UI/API triggers processing for one ticket or all tickets.
3. **Resolution orchestration**
   - `resolve_ticket(...)` normalizes context, classifies, then runs the ReAct loop.
4. **Decision and action**
   - ReAct iterates through Reason -> Action -> Observe with tool calls.
   - Safety checks enforce escalation when confidence is low or policy constraints are triggered.
5. **Audit and outputs**
   - Every processing step is written to Mongo `audit_logs` and mirrored to `audit_log.json`.

## API Endpoints
- `GET /` -> serves web console
- `GET /api/health` -> liveness check
- `POST /api/seed` -> reseed data from `data/*.json`
- `GET /api/tickets` -> list tickets
- `GET /api/tickets/{ticket_id}` -> ticket details
- `POST /api/tickets/{ticket_id}/process` -> process one ticket
- `POST /api/process-all` -> process all tickets concurrently
- `GET /api/audit-logs` -> retrieve execution history
- `GET /api/summary` -> counts and status breakdown

## Data Compatibility Notes
- Supports schema normalization:
  - `customer_email` -> internal `email`
  - `body` -> internal `text`
- Attempts to extract `order_id` from ticket text (example: `ORD-1001`).
- If order id is missing, falls back to latest customer order.

## Guardrails and Failure Handling
- `issue_refund` is protected and only allowed after successful `check_refund_eligibility`.
- Simulated flaky failures are handled with retries and conservative fallbacks.
- Escalation is forced for high-risk signals (for example legal/fraud/human-request patterns or low-confidence decisions).
- Dead letters are recorded for uncaught ticket-processing exceptions.

## Docker
- Start all services: `docker compose up --build`
- Containers:
  - `mongodb` on `27017`
  - `agent` serving API + UI on `8000`

## Troubleshooting
- API not starting:
  - verify Python version (3.11+ suggested)
  - re-run `pip install -r requirements.txt`
- DB issues:
  - verify `MONGO_URI` in `.env`
  - ensure Mongo is running (`docker compose up` is easiest)
- LLM appears inactive:
  - verify `GEMINI_API_KEY` is set
  - if missing/invalid, system falls back to heuristic mode
