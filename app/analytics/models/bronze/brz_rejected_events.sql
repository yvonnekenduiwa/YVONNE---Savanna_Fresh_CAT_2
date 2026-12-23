-- description: Events that failed validation, with the reason and the raw payload.
-- materialization: rebuild
SELECT * FROM src.rejected_events
