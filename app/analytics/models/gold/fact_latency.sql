-- description: Latency samples at event grain (pipeline and end-to-end measures).
-- materialization: upsert
-- natural_key: event_id
SELECT
    l.event_id,
    l.event_time,
    dd.date_key,
    l.mode,
    l.pipeline_latency_ms,
    l.e2e_latency_ms,
    l.dashboard_observed
FROM stg_latency l
LEFT JOIN dim_date dd ON dd.date = substr(l.event_time, 1, 10)
