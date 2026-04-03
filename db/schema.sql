-- Observability Agent Database Schema

CREATE TABLE IF NOT EXISTS logs (
    id               SERIAL PRIMARY KEY,
    timestamp        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    level            VARCHAR(10) NOT NULL,
    service          VARCHAR(50) NOT NULL,
    endpoint         VARCHAR(100) NOT NULL,
    status_code      INTEGER NOT NULL,
    response_time_ms FLOAT NOT NULL,
    message          TEXT NOT NULL,
    trace_id         VARCHAR(36) NOT NULL,
    metadata         JSONB DEFAULT '{}'
);

CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON logs (timestamp);
CREATE INDEX IF NOT EXISTS idx_logs_level ON logs (level);
CREATE INDEX IF NOT EXISTS idx_logs_timestamp_level ON logs (timestamp, level);

CREATE TABLE IF NOT EXISTS metrics (
    id             SERIAL PRIMARY KEY,
    timestamp      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    metric_name    VARCHAR(50) NOT NULL,
    metric_value   FLOAT NOT NULL,
    dimensions     JSONB DEFAULT '{}',
    window_seconds INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON metrics (timestamp);
CREATE INDEX IF NOT EXISTS idx_metrics_metric_name ON metrics (metric_name);

CREATE TABLE IF NOT EXISTS alerts (
    id         SERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    alert_name VARCHAR(100) NOT NULL,
    severity   VARCHAR(10) NOT NULL,
    condition  TEXT NOT NULL,
    summary    TEXT NOT NULL,
    status     VARCHAR(15) NOT NULL DEFAULT 'OPEN',
    notified   BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_alerts_created_at ON alerts (created_at);

CREATE TABLE IF NOT EXISTS agent_activity (
    id        SERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    action    VARCHAR(50) NOT NULL,
    details   JSONB DEFAULT '{}'
);
