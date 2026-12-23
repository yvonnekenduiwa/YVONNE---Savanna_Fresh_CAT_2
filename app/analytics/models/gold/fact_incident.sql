-- description: Incident episodes at incident grain with point-in-time dimension keys and the operator acknowledgement (MTTA source).
-- materialization: upsert
-- natural_key: incident_id
SELECT
    i.incident_id,
    i.started_at,
    i.confirmed_at,
    a.acknowledged_at,
    i.resolved_at,
    dd.date_key,
    r.storage_room_key,
    se.sensor_key,
    i.status,
    i.peak_temperature,
    i.breach_seconds,
    i.duration_minutes,
    i.is_confirmed,
    i.is_resolved,
    CASE WHEN a.acknowledged_at IS NULL THEN 0 ELSE 1 END AS is_acknowledged
FROM stg_incident_states i
LEFT JOIN dim_date dd ON dd.date = substr(i.started_at, 1, 10)
LEFT JOIN dim_storage_room r
       ON r.storage_room_id = i.storage_room_id
      AND i.started_at >= r.valid_from
      AND (r.valid_to IS NULL OR i.started_at < r.valid_to)
LEFT JOIN dim_sensor se
       ON se.sensor_id = i.sensor_id
      AND i.started_at >= se.valid_from
      AND (se.valid_to IS NULL OR i.started_at < se.valid_to)
LEFT JOIN stg_acknowledgements a ON a.incident_id = i.incident_id
