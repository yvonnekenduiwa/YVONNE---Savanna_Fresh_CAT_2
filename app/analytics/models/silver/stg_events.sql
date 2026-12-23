-- description: Conformed sensor events with room context and a late-arrival flag.
-- materialization: upsert
-- natural_key: event_id
SELECT
    r.event_id,
    r.sensor_id,
    r.storage_room_id,
    rm.room_name,
    r.branch_id,
    b.branch_name,
    r.event_time,
    r.ingestion_time,
    r.received_time,
    r.temperature_celsius,
    r.humidity_percentage,
    r.event_type,
    r.is_simulated,
    r.mode,
    CASE WHEN l.event_id IS NULL THEN 0 ELSE 1 END AS is_late,
    substr(r.event_time, 1, 10) AS event_date
FROM brz_raw_events r
LEFT JOIN brz_storage_rooms rm ON rm.storage_room_id = r.storage_room_id
LEFT JOIN brz_branches b ON b.branch_id = r.branch_id
LEFT JOIN (SELECT DISTINCT event_id FROM brz_late_events) l ON l.event_id = r.event_id
