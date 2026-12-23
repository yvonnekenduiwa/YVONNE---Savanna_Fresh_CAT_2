-- description: End-to-end and pipeline latency samples, one per processed event.
-- materialization: rebuild
SELECT * FROM src.latency_measurements
