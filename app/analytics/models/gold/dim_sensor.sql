-- description: Sensor dimension with SCD2 history (room assignment and sensor type).
-- materialization: scd2
-- natural_key: sensor_id
-- tracked: storage_room_id, sensor_type
-- surrogate_key: sensor_key
SELECT
    sensor_id,
    storage_room_id,
    sensor_type
FROM brz_sensors
