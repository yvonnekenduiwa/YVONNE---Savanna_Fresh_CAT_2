-- Savanna Fresh cold-chain monitoring database (SQLite).
-- All timestamps are fixed-width UTC ISO-8601 strings (see app/common/timeutil.py).

CREATE TABLE IF NOT EXISTS branches (
    branch_id   TEXT PRIMARY KEY,
    branch_name TEXT NOT NULL,
    city        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS storage_rooms (
    storage_room_id TEXT PRIMARY KEY,
    branch_id       TEXT NOT NULL REFERENCES branches(branch_id),
    room_name       TEXT NOT NULL,
    target_min_c    REAL NOT NULL,
    target_max_c    REAL NOT NULL,
    capacity_litres INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS sensors (
    sensor_id       TEXT PRIMARY KEY,
    storage_room_id TEXT NOT NULL REFERENCES storage_rooms(storage_room_id),
    sensor_type     TEXT NOT NULL,
    installed_at    TEXT NOT NULL
);

-- Every valid event that reached the processor (deduplicated on event_id).
CREATE TABLE IF NOT EXISTS raw_events (
    event_id            TEXT PRIMARY KEY,
    sensor_id           TEXT NOT NULL,
    storage_room_id     TEXT NOT NULL,
    branch_id           TEXT NOT NULL,
    event_time          TEXT NOT NULL,
    ingestion_time      TEXT NOT NULL,
    received_time       TEXT NOT NULL,
    temperature_celsius REAL NOT NULL,
    humidity_percentage REAL,
    event_type          TEXT NOT NULL,
    is_simulated        INTEGER NOT NULL DEFAULT 1,
    mode                TEXT NOT NULL DEFAULT 'live',
    kafka_partition     INTEGER,
    kafka_offset        INTEGER,
    payload             TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_raw_events_event_time ON raw_events(event_time);
CREATE INDEX IF NOT EXISTS idx_raw_events_sensor_time ON raw_events(sensor_id, event_time);
CREATE INDEX IF NOT EXISTS idx_raw_events_room_time ON raw_events(storage_room_id, event_time);

-- Events that failed validation (malformed JSON, missing fields, impossible values).
CREATE TABLE IF NOT EXISTS rejected_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    received_time TEXT NOT NULL,
    error       TEXT NOT NULL,
    raw_payload TEXT
);
CREATE INDEX IF NOT EXISTS idx_rejected_received ON rejected_events(received_time);

-- Duplicate deliveries (same event_id seen again). Kept for observability, not counted twice.
CREATE TABLE IF NOT EXISTS duplicate_events (
    event_id   TEXT NOT NULL,
    seen_at    TEXT NOT NULL,
    kafka_partition INTEGER,
    kafka_offset    INTEGER,
    PRIMARY KEY (event_id, seen_at)
);

-- Five-minute event-time tumbling-window aggregates, one row per sensor/window.
CREATE TABLE IF NOT EXISTS window_aggregates (
    window_id       TEXT PRIMARY KEY,
    sensor_id       TEXT NOT NULL,
    storage_room_id TEXT NOT NULL,
    window_start    TEXT NOT NULL,
    window_end      TEXT NOT NULL,
    avg_temperature REAL NOT NULL,
    min_temperature REAL NOT NULL,
    max_temperature REAL NOT NULL,
    readings        INTEGER NOT NULL,
    late_events     INTEGER NOT NULL DEFAULT 0,
    emitted_at      TEXT NOT NULL,
    UNIQUE (sensor_id, window_start)
);
CREATE INDEX IF NOT EXISTS idx_windows_start ON window_aggregates(window_start);
CREATE INDEX IF NOT EXISTS idx_windows_room_start ON window_aggregates(storage_room_id, window_start);

-- Events that arrived after their window had already been emitted.
CREATE TABLE IF NOT EXISTS late_events (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id        TEXT NOT NULL,
    sensor_id       TEXT NOT NULL,
    event_time      TEXT NOT NULL,
    arrived_at      TEXT NOT NULL,
    window_start    TEXT NOT NULL,
    reason          TEXT NOT NULL,
    UNIQUE (event_id, window_start)
);
CREATE INDEX IF NOT EXISTS idx_late_arrived ON late_events(arrived_at);

-- Temperature-breach incidents (one row per breach episode).
CREATE TABLE IF NOT EXISTS incidents (
    incident_id     TEXT PRIMARY KEY,
    storage_room_id TEXT NOT NULL,
    sensor_id       TEXT NOT NULL,
    started_at      TEXT NOT NULL,
    last_breach_at  TEXT NOT NULL,
    confirmed_at    TEXT,
    resolved_at     TEXT,
    peak_temperature REAL NOT NULL,
    status          TEXT NOT NULL,           -- OPEN | CONFIRMED | RESOLVED
    breach_seconds  REAL,
    resolution_reason TEXT,
    UNIQUE (storage_room_id, started_at)
);
CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents(status);
CREATE INDEX IF NOT EXISTS idx_incidents_room ON incidents(storage_room_id, started_at);

-- SMS notification attempts (one confirmed alert per incident, retries numbered).
CREATE TABLE IF NOT EXISTS notifications (
    notification_id TEXT PRIMARY KEY,
    incident_id     TEXT NOT NULL REFERENCES incidents(incident_id),
    channel         TEXT NOT NULL,           -- sms
    status          TEXT NOT NULL,           -- SENT | SIMULATED | NOT_CONFIGURED | FAILED
    provider        TEXT NOT NULL,           -- africastalking-sandbox | simulation
    recipient       TEXT,
    message         TEXT NOT NULL,
    api_status      TEXT,
    response        TEXT,
    attempted_at    TEXT NOT NULL,
    completed_at    TEXT,
    error           TEXT,
    attempt_no      INTEGER NOT NULL DEFAULT 1,
    UNIQUE (incident_id, channel, attempt_no)
);
CREATE INDEX IF NOT EXISTS idx_notifications_incident ON notifications(incident_id);

-- End-to-end latency samples (one row per processed event).
CREATE TABLE IF NOT EXISTS latency_measurements (
    event_id            TEXT PRIMARY KEY,
    event_time          TEXT NOT NULL,
    ingestion_time      TEXT NOT NULL,
    processing_time     TEXT NOT NULL,
    db_write_time       TEXT NOT NULL,
    dashboard_observed_at TEXT,
    mode                TEXT NOT NULL DEFAULT 'live',
    pipeline_latency_ms REAL,
    e2e_latency_ms      REAL
);
CREATE INDEX IF NOT EXISTS idx_latency_unobserved ON latency_measurements(dashboard_observed_at);
CREATE INDEX IF NOT EXISTS idx_latency_mode ON latency_measurements(mode);

-- Offsets committed by the stream processor (for recovery evidence and the dashboard).
CREATE TABLE IF NOT EXISTS consumer_offsets_log (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id TEXT NOT NULL,
    topic    TEXT NOT NULL,
    partition INTEGER NOT NULL,
    offset   INTEGER NOT NULL,
    logged_at TEXT NOT NULL,
    note     TEXT
);

-- Heartbeats so the dashboard can show the true state of each service.
CREATE TABLE IF NOT EXISTS service_heartbeats (
    service    TEXT PRIMARY KEY,
    status     TEXT NOT NULL,
    detail     TEXT,
    pid        INTEGER,
    updated_at TEXT NOT NULL
);

-- Processing errors (never silently swallowed).
CREATE TABLE IF NOT EXISTS processing_errors (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    ts        TEXT NOT NULL,
    component TEXT NOT NULL,
    message   TEXT NOT NULL,
    detail    TEXT
);

-- Each dashboard refresh records when it happened and how many events it observed.
CREATE TABLE IF NOT EXISTS dashboard_refreshes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    refreshed_at    TEXT NOT NULL,
    events_observed INTEGER NOT NULL DEFAULT 0
);

-- Operator acknowledgements of alerts (human-in-the-loop record, added for CAT 2).
-- One row per incident: the first acknowledgement is the one that counts for MTTA.
CREATE TABLE IF NOT EXISTS alert_acknowledgements (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id     TEXT NOT NULL UNIQUE REFERENCES incidents(incident_id),
    acknowledged_at TEXT NOT NULL,
    acknowledged_by TEXT NOT NULL,
    note            TEXT
);
