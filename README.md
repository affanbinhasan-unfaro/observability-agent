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
│  (psycopg2, sync)    │   │  + React Frontend (port 5173)│
│  Gemini LLM analysis │   │  Dark theme · Recharts       │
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
├── agent/                 # Standalone AI agent process (sync psycopg2)
│   ├── __init__.py
│   ├── interfaces.py      # Abstract base classes
│   ├── config.py          # Agent config (reads root .env)
│   ├── connection.py      # psycopg2 connection pool
│   ├── queries.py         # Synchronous SQL queries
│   ├── gemini_client.py   # Gemini API wrapper (single-attempt, JSON extraction)
│   ├── analyzer.py        # Log analysis via Gemini LLM
│   ├── metrics.py         # Compute & store metrics (error rate, latency, throughput)
│   ├── alerting.py        # Threshold-based alert rules
│   ├── notifier.py        # SMTP email notifications
│   └── scheduler.py       # Main orchestration loop
├── api/
│   ├── main.py            # Dashboard FastAPI app (port 8001)
│   └── dashboard_routes.py # /api/dashboard/* endpoints
├── dashboard/             # React + Vite frontend (dark theme)
│   └── src/
│       ├── App.jsx        # Main layout, tabs, 60s auto-refresh
│       ├── App.css        # Dark theme CSS
│       ├── api.js         # API client (minutes-based params)
│       └── components/
│           ├── TimeRangeSelector.jsx  # 5m/10m/15m/30m/45m/1h/6h/24h/7d
│           ├── KpiCards.jsx           # Uptime, P95, Error Rate, Requests
│           ├── TrafficChart.jsx       # Area chart (requests + errors)
│           ├── ResponseTimeChart.jsx  # Bar chart (avg + P95 latency)
│           ├── LogDistributionCharts.jsx # 4 donut charts by log level
│           ├── ErrorLogsTable.jsx     # ERROR/CRITICAL logs table
│           └── AlertsTable.jsx        # Alerts with severity/status badges
├── db/
│   ├── models.py          # SQLAlchemy async models
│   ├── schema.sql         # Raw SQL (used by docker-compose init)
│   ├── connection.py      # Async engine + session factory
│   └── queries.py         # Reusable async query functions
├── alembic/               # Database migrations
├── config.py              # Main app config (pydantic-settings, extra=ignore)
├── docker-compose.yml     # PostgreSQL + MailHog
├── requirements.txt
└── .env.example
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

# Chaos Engine
CHAOS_ENABLED=true
CHAOS_ERROR_RATE=0.15
CHAOS_SLOW_RATE=0.10
CHAOS_MAX_DELAY_MS=5000

# Agent
AGENT_POLL_INTERVAL_SECONDS=30
LOG_LOOKBACK=300
METRICS_WINDOW=300
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash

# Email (MailHog defaults for local testing)
SMTP_HOST=localhost
SMTP_PORT=1025
SMTP_USE_TLS=false
ALERT_FROM_EMAIL=agent@observability.local
ALERT_TO_EMAILS=["ops@observability.local"]
```

### 3. Create database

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

Open five terminals, all from the `observability-agent/` directory with the venv activated.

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

**Terminal 4 — Observability Agent** _(AI analysis + metrics + alerts)_
```bash
python -m agent.scheduler
```

**Terminal 5 — React dashboard**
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

## Observability Agent

The agent runs as a standalone synchronous process (psycopg2, separate from the async FastAPI app) on a configurable loop interval.

### Cycle steps (every `AGENT_POLL_INTERVAL_SECONDS`)

1. **Log Analysis** — fetches logs from the last `LOG_LOOKBACK` seconds, runs a quick local check (error rate, critical count, avg latency), then calls Gemini for deep anomaly detection if thresholds are exceeded
2. **Metrics Computation** — computes and stores `error_rate`, `p50/p95/p99_latency`, `request_count`, `throughput_rpm`, per-endpoint error rates
3. **Alert Evaluation** — fires threshold-based alerts (configurable error rate and latency limits)
4. **Notifications** — sends email via SMTP for any new alerts

### Agent configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `AGENT_POLL_INTERVAL_SECONDS` | `30` | How often the agent runs a cycle |
| `LOG_LOOKBACK` | `300` | Seconds of logs to fetch per cycle (5 minutes) |
| `METRICS_WINDOW` | `300` | Seconds window for metric aggregation |
| `GEMINI_API_KEY` | — | Required for LLM log analysis |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model to use |
| `ALERT_ERROR_RATE_MEDIUM` | `0.05` | Error rate threshold for MEDIUM alert |
| `ALERT_ERROR_RATE_CRITICAL` | `0.15` | Error rate threshold for CRITICAL alert |
| `ALERT_P99_LATENCY_HIGH` | `2000` | P99 latency ms threshold for HIGH alert |

### Gemini behaviour

- Single attempt per call — no retries. If the API call fails, an alert is created automatically.
- Responses with markdown fences (` ```json ... ``` `) are extracted automatically before JSON parsing.

## Dashboard

Dark-themed React dashboard at `http://localhost:5173` with:

- **Time range selector** — 5m / 10m / 15m / 30m / 45m / 1h / 6h / 24h / 7d (auto-selects bucket granularity)
- **KPI cards** — Uptime %, Response Time P95, Error Rate, Total Requests
- **Traffic chart** — Area chart of requests and errors over time
- **Response time chart** — Bar chart of avg and P95 latency per bucket
- **Log distribution** — 4 donut charts (INFO / WARN / ERROR / CRITICAL)
- **Error logs table** — Recent ERROR and CRITICAL logs with colour badges
- **Alerts tab** — All alerts with severity, condition, summary, and status
- **Auto-refresh** every 60 seconds

## Dashboard API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/dashboard/log-summary?minutes=1440` | Log counts by level |
| GET | `/api/dashboard/traffic?minutes=1440&bucket_minutes=60` | Time-series traffic data |
| GET | `/api/dashboard/response-time?minutes=1440&bucket_minutes=60` | Time-series latency data |
| GET | `/api/dashboard/recent-logs?minutes=1440` | Recent ERROR/CRITICAL logs |
| GET | `/api/dashboard/metrics` | Latest computed metrics |
| GET | `/api/dashboard/alerts` | All open alerts |

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Mock app & Dashboard API | Python 3.11, FastAPI, Uvicorn |
| ORM & migrations | SQLAlchemy (async), Alembic |
| Database drivers | asyncpg (async app), psycopg2 (sync agent) |
| Validation | Pydantic v2, pydantic-settings |
| Dashboard | React 19, Vite, Recharts |
| Agent intelligence | Google Gemini API (`google-genai`) |
| Email | smtplib + MIME (sync) |
| Local email testing | MailHog (`docker-compose up -d mailhog`) |
