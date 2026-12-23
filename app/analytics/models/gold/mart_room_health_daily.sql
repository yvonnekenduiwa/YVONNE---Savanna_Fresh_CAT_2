-- description: Room-day health with time-weighted in-range minutes. Each reading is weighted by the gap to the next reading per sensor, capped at 15 minutes (last reading 5 minutes) - an approximation, documented in DATA_MODEL.md.
-- materialization: rebuild
WITH ordered AS (
    SELECT
        f.storage_room_key,
        f.date_key,
        f.in_target_range,
        julianday(f.event_time) AS jd,
        julianday(LEAD(f.event_time) OVER (PARTITION BY f.sensor_key ORDER BY f.event_time)) AS next_jd
    FROM fact_temperature_event f
),
weighted AS (
    SELECT
        storage_room_key,
        date_key,
        in_target_range,
        CASE WHEN next_jd IS NULL THEN 5.0 ELSE MIN((next_jd - jd) * 1440.0, 15.0) END AS interval_minutes
    FROM ordered
)
SELECT
    w.date_key,
    dd.date,
    w.storage_room_key,
    d.room_name,
    d.branch_id,
    d.capacity_litres,
    COUNT(*) AS readings,
    ROUND(SUM(w.interval_minutes), 2) AS monitored_minutes,
    ROUND(SUM(CASE WHEN w.in_target_range = 1 THEN w.interval_minutes ELSE 0 END), 2) AS in_range_minutes,
    ROUND(
        100.0 * SUM(CASE WHEN w.in_target_range = 1 THEN w.interval_minutes ELSE 0 END)
        / NULLIF(SUM(w.interval_minutes), 0), 2
    ) AS compliance_pct,
    ROUND(SUM(CASE WHEN w.in_target_range = 1 THEN d.capacity_litres * w.interval_minutes ELSE 0 END), 2) AS in_range_litre_minutes,
    ROUND(SUM(d.capacity_litres * w.interval_minutes), 2) AS monitored_litre_minutes
FROM weighted w
LEFT JOIN dim_date dd ON dd.date_key = w.date_key
LEFT JOIN dim_storage_room d ON d.storage_room_key = w.storage_room_key
GROUP BY w.date_key, dd.date, w.storage_room_key, d.room_name, d.branch_id, d.capacity_litres
