# Observability Agent

An AI-powered observability system that monitors a mock application, derives metrics, creates alerts, and visualises everything through a live dashboard.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│           Mock Application  (port 8000)                 │
│   API Endpoints · Log Emitter · Chaos Engine            │
└───────────────────────┬─────────────────────────────────┘
                        │ writes structured logs
                        ▼
┌─────────────────────────────────────────────────────────┐
│                    PostgreSQL                           │
│        logs · metrics · alerts · agent_activity        │
└──────────┬──────────────────────────┬───────────────────┘
           │ reads / writes           │ reads
           ▼                          ▼
┌──────────────────────┐   ┌──────────────────────────────┐
│  Observability Agent │   │  Dashboard API  (port 8001)  │
│  (metrics + alerts)  │   │  + React Frontend (port 5173)│
└──────────────────────┘   └──────────────────────────────┘
```

## Project Structure

```
observability-agent/
├── mock_app/
│   ├── main.py            # FastAPI server (port 8000)
│   ├── chaos.py           # Pure-ASGI chaos middleware
│   ├── log_emitter.py     # Structured log writer to Postgres
│   ├── scenarios.py       # Predefined failure scenarios
│   ├── traffic.py         # Standalone traffic simulator
│   └── routes/
│       ├── health.py      # GET  /health
│       ├── users.py       # GET  /api/users/{id}  POST /api/users
│       ├── orders.py      # GET  /api/orders       POST /api/orders
│       ├── process.py     # POST /api/process
│       ├── upload.py      # POST /api/upload
│       └── auth.py        # POST /api/auth/login
├── agent/                 # Agent module (interfaces ready, implementation TBD)
│   └── interfaces.py      # Abstract base classes for metrics / alerting / scheduler
├── api/
│   ├── main.py            # Dashboard FastAPI app (port 8001)
│   └── dashboard_routes.py
├── dashboard/             # React + Vite frontend
│   └── src/
│       ├── App.jsx
│       ├── api.js
│       └── components/
│           ├── AlertsPanel.jsx
│           ├── MetricsPanel.jsx
│           └── LogSummaryPanel.jsx
├── db/
│   ├── models.py          # SQLAlchemy async models
│   ├── schema.sql         # Raw SQL (used by docker-compose init)
│   ├── connection.py      # Async engine + session factory
│   └── queries.py         # Reusable async query functions
├── alembic/               # Database migrations
├── config.py              # All config via environment variables
├── docker-compose.yml     # PostgreSQL + MailHog
└── requirements.txt
```

## Prerequisites

- Python 3.11+
- Node.js 22+ (via nvm recommended)
- PostgreSQL 15+ (local install or Docker)
- Docker (optional, for MailHog)

## Setup

### 1. Clone and create virtual environment

```bash
cd observability-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your values:

```env
DATABASE_URL=postgresql+asyncpg://username:password@localhost:5432/observability
DATABASE_URL_SYNC=postgresql://username:password@localhost:5432/observability
CHAOS_ENABLED=true
CHAOS_ERROR_RATE=0.15
SMTP_HOST=localhost
SMTP_PORT=1025
GEMINI_API_KEY=your-gemini-api-key   # needed only when agent is implemented
```

### 3. Create databases

```bash
psql -U postgres -c "CREATE DATABASE observability;"
```

### 4. Run migrations

```bash
alembic upgrade head
```

### 5. (Optional) Start MailHog for email testing

```bash
docker-compose up -d mailhog
# View captured emails at http://localhost:8025
```

## Running

Open four terminals, all from the `observability-agent/` directory with the venv activated.

**Terminal 1 — Mock application**
```bash
uvicorn mock_app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 — Dashboard API**
```bash
uvicorn api.main:app --host 0.0.0.0 --port 8001 --reload
```

**Terminal 3 — Traffic simulator** _(generates continuous log data)_
```bash
python -m mock_app.traffic
```

**Terminal 4 — React dashboard**
```bash
cd dashboard
nvm use 22
npm run dev
# Open http://localhost:5173
```

## Mock App Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Always 200 — no chaos |
| GET | `/api/users/{id}` | User lookup with simulated DB errors |
| POST | `/api/users` | User creation |
| GET | `/api/orders` | List orders with pool exhaustion simulation |
| POST | `/api/orders` | Create order with payment failure simulation |
| POST | `/api/process` | Long-running task with worker crash simulation |
| POST | `/api/upload` | File upload with storage failure simulation |
| POST | `/api/auth/login` | Auth with account lockout simulation |

### Admin endpoints

```bash
# Toggle chaos on/off
curl -X POST "http://localhost:8000/admin/chaos?enabled=false"

# Trigger a failure scenario
curl -X POST http://localhost:8000/admin/scenario/deployment_spike
curl -X POST http://localhost:8000/admin/scenario/database_pool_exhaustion
curl -X POST http://localhost:8000/admin/scenario/memory_leak
curl -X POST http://localhost:8000/admin/scenario/cascading_failure

# View request stats
curl http://localhost:8000/admin/stats
```

## Chaos Engine

The chaos engine injects realistic failures controlled by environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `CHAOS_ENABLED` | `true` | Master on/off switch |
| `CHAOS_ERROR_RATE` | `0.15` | Probability of injecting a 5xx error |
| `CHAOS_SLOW_RATE` | `0.10` | Probability of injecting a delay |
| `CHAOS_MAX_DELAY_MS` | `5000` | Maximum artificial delay in ms |

### Failure scenarios

| Scenario | Behaviour |
|----------|-----------|
| `database_pool_exhaustion` | Error rate ramps from 15% → 80% over 2 minutes then resets |
| `memory_leak` | Response times gradually increase from normal → 3–8s over 5 minutes |
| `cascading_failure` | 60% error rate across downstream endpoints for 30 seconds |
| `deployment_spike` | 90% error rate for 30s, drops to 5% for 2 minutes, then normal |

## Database Schema

| Table | Written by | Purpose |
|-------|-----------|---------|
| `logs` | Mock app (every request) | Raw structured logs |
| `metrics` | Agent (on schedule) | Derived aggregated metrics |
| `alerts` | Agent (on threshold breach) | Fired alert records |
| `agent_activity` | Agent (each cycle) | Agent's own audit trail |

## Dashboard

The React dashboard auto-refreshes every 60 seconds and shows three panels:

- **Log Summary** — INFO / WARN / ERROR / CRITICAL counts for the last 60 minutes
- **Metrics** — Error rate, P95 latency, request count (populated by agent)
- **Alerts** — Last 20 alerts with severity, summary, and status (populated by agent)

## Agent Integration

The agent module interfaces are defined in `agent/interfaces.py`. To integrate your agent implementation:

1. Implement `LogAnalyzerInterface` in `agent/analyzer.py`
2. Implement `MetricsEngineInterface` in `agent/metrics.py` — writes to `metrics` table via `db/queries.py`
3. Implement `AlertManagerInterface` in `agent/alerting.py` — writes to `alerts` table via `db/queries.py`
4. Implement `AgentSchedulerInterface` in `agent/scheduler.py` — orchestrates the cycle

All query helpers are ready in `db/queries.py`:
- `insert_metric(session, metric_data)` — write a metric row
- `insert_alert(session, alert_data)` — write an alert row
- `get_recent_logs(session, minutes, level)` — fetch logs for analysis
- `get_log_counts_by_level(session, minutes)` — aggregated counts

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Mock app & API | Python 3.11, FastAPI, Uvicorn |
| ORM & migrations | SQLAlchemy (async), Alembic |
| Database driver | asyncpg (async), psycopg2 (sync/migrations) |
| Validation | Pydantic v2 |
| Dashboard | React 19, Vite |
| Agent intelligence | Gemini API (integration pending) |
| Email | aiosmtplib + Jinja2 templates |
| Local email testing | MailHog |
