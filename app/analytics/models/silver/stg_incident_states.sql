-- description: Incident episodes with derived duration and state flags.
-- materialization: upsert
-- natural_key: incident_id
SELECT
    incident_id,
    storage_room_id,
    sensor_id,
    started_at,
    last_breach_at,
    confirmed_at,
    resolved_at,
    peak_temperature,
    status,
    breach_seconds,
    COALESCE(resolution_reason, '') AS resolution_reason,
    CASE WHEN confirmed_at IS NULL THEN 0 ELSE 1 END AS is_confirmed,
    CASE WHEN resolved_at IS NULL THEN 0 ELSE 1 END AS is_resolved,
    ROUND((julianday(COALESCE(resolved_at, last_breach_at)) - julianday(started_at)) * 1440.0, 2) AS duration_minutes
FROM brz_incidents
