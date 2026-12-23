-- description: Window aggregates at sensor-window grain with point-in-time dimension keys.
-- materialization: upsert
-- natural_key: window_id
SELECT
    w.window_id,
    w.window_start,
    w.window_date,
    dd.date_key,
    r.storage_room_key,
    se.sensor_key,
    br.branch_key,
    w.avg_temperature,
    w.min_temperature,
    w.max_temperature,
    w.readings,
    w.late_events
FROM stg_windows w
LEFT JOIN dim_date dd ON dd.date = w.window_date
LEFT JOIN dim_storage_room r
       ON r.storage_room_id = w.storage_room_id
      AND w.window_start >= r.valid_from
      AND (r.valid_to IS NULL OR w.window_start < r.valid_to)
LEFT JOIN dim_sensor se
       ON se.sensor_id = w.sensor_id
      AND w.window_start >= se.valid_from
      AND (se.valid_to IS NULL OR w.window_start < se.valid_to)
LEFT JOIN dim_branch br ON br.branch_id = w.branch_id
