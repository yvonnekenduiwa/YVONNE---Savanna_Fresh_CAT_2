-- description: Latency samples with an observation flag for the dashboard-measured end-to-end path.
-- materialization: upsert
-- natural_key: event_id
SELECT
    event_id,
    event_time,
    ingestion_time,
    processing_time,
    dashboard_observed_at,
    mode,
    pipeline_latency_ms,
    e2e_latency_ms,
    CASE WHEN dashboard_observed_at IS NULL THEN 0 ELSE 1 END AS dashboard_observed
FROM brz_latency_measurements
