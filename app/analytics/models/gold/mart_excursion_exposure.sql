-- description: Room-day excursion exposure in degree-minutes outside the target range, time-weighted like mart_room_health_daily. The KES conversion of a degree-minute is an explicit assumption in the ROI model, not a measured value.
-- materialization: rebuild
WITH ordered AS (
    SELECT
        f.storage_room_key,
        f.date_key,
        f.temperature_celsius,
        r.target_min_c,
        r.target_max_c,
        julianday(f.event_time) AS jd,
        julianday(LEAD(f.event_time) OVER (PARTITION BY f.sensor_key ORDER BY f.event_time)) AS next_jd
    FROM fact_temperature_event f
    JOIN dim_storage_room r ON r.storage_room_key = f.storage_room_key
),
weighted AS (
    SELECT
        storage_room_key,
        date_key,
        temperature_celsius,
        target_min_c,
        target_max_c,
        CASE WHEN next_jd IS NULL THEN 5.0 ELSE MIN((next_jd - jd) * 1440.0, 15.0) END AS interval_minutes
    FROM ordered
)
SELECT
    date_key,
    storage_room_key,
    ROUND(SUM(
        CASE
            WHEN temperature_celsius > target_max_c THEN (temperature_celsius - target_max_c) * interval_minutes
            WHEN temperature_celsius < target_min_c THEN (target_min_c - temperature_celsius) * interval_minutes
            ELSE 0
        END
    ), 2) AS excursion_degree_minutes,
    ROUND(SUM(
        CASE WHEN temperature_celsius > target_max_c OR temperature_celsius < target_min_c
             THEN interval_minutes ELSE 0 END
    ), 2) AS excursion_minutes
FROM weighted
GROUP BY date_key, storage_room_key
