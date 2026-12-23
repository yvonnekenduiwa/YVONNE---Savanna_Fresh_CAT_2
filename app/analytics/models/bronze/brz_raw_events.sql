-- description: Raw sensor events exactly as accepted by the operational pipeline (deduplicated by event_id).
-- materialization: rebuild
SELECT * FROM src.raw_events
