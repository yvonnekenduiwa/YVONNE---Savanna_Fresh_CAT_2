-- description: Events that arrived after their window was emitted - a subset of accepted events.
-- materialization: rebuild
SELECT * FROM src.late_events
