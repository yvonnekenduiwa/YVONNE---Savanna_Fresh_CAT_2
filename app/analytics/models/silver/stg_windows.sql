-- description: Emitted window aggregates with room and branch context.
-- materialization: upsert
-- natural_key: window_id
SELECT
    w.window_id,
    w.sensor_id,
    w.storage_room_id,
    rm.room_name,
    rm.branch_id,
    w.window_start,
    w.window_end,
    w.avg_temperature,
    w.min_temperature,
    w.max_temperature,
    w.readings,
    w.late_events,
    w.emitted_at,
    substr(w.window_start, 1, 10) AS window_date
FROM brz_window_aggregates w
LEFT JOIN brz_storage_rooms rm ON rm.storage_room_id = w.storage_room_id
