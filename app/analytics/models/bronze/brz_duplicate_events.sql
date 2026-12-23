-- description: Duplicate deliveries of an event_id already accepted; never counted twice.
-- materialization: rebuild
SELECT * FROM src.duplicate_events
