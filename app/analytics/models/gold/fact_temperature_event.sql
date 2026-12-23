-- description: Temperature events at event grain with point-in-time dimension keys and target-range evaluation from the SCD2 room version.
-- materialization: upsert
-- natural_key: event_id
SELECT
    e.event_id,
    e.event_time,
    e.event_date,
    dd.date_key,
    r.storage_room_key,
    se.sensor_key,
    br.branch_key,
    e.temperature_celsius,
    e.humidity_percentage,
    e.is_late,
    e.mode,
    CASE
        WHEN e.temperature_celsius BETWEEN r.target_min_c AND r.target_max_c THEN 1
        ELSE 0
    END AS in_target_range
FROM stg_events e
LEFT JOIN dim_date dd ON dd.date = e.event_date
LEFT JOIN dim_storage_room r
       ON r.storage_room_id = e.storage_room_id
      AND e.event_time >= r.valid_from
      AND (r.valid_to IS NULL OR e.event_time < r.valid_to)
LEFT JOIN dim_sensor se
       ON se.sensor_id = e.sensor_id
      AND e.event_time >= se.valid_from
      AND (se.valid_to IS NULL OR e.event_time < se.valid_to)
LEFT JOIN dim_branch br ON br.branch_id = e.branch_id
