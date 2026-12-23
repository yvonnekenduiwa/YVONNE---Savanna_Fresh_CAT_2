# Consumer Failure and Offset Recovery Test

- Started: 2026-12-21T13:22:24.448690Z
- Finished: 2026-12-21T13:23:00.078530Z
- Topic: `cold-chain-recovery-test-20261221162224` (3 partitions, key = sensor_id)
- Consumer group: `recovery-demo-group-20261221162224`

## Result

**PASSED**

| Metric | Value |
|---|---|
| Events produced | 60 |
| Events processed | 60 |
| Duplicate events (replays deduplicated) | 0 |
| Committed offset before failure | 30 |
| Committed offset after recovery | 60 |
| Events produced during downtime | 30 |
| Lag before restart | 30 |
| Lag after restart | 0 |
| Independent replay (new group) | 60 events |

## Steps

| # | Step | At | Details |
|---|---|---|---|
| 1 | consumer_started | 2026-12-21T13:22:25.107532Z | `{"pid": 24960, "group": "recovery-demo-group-20261221162224", "topic": "cold-chain-recovery-test-20261221162224", "db": "data/recovery_test.db"}` |
| 2 | batch_a_processed | 2026-12-21T13:22:28.747408Z | `{"produced": 30, "processed": 30, "offsets": {"committed": 30, "end": 30, "lag": 0}, "per_partition": {"0": {"committed": 15, "end": 15, "lag": 0}, "1": {"committed": 10, "end": 10, "lag": 0}, "2": {"committed": 5, "end"` |
| 3 | consumer_killed | 2026-12-21T13:22:28.901039Z | `{"pid": 24960, "broker_still_running": true}` |
| 4 | batch_b_produced_while_down | 2026-12-21T13:22:32.206860Z | `{"produced": 30, "offsets": {"committed": 30, "end": 60, "lag": 30}, "per_partition": {"0": {"committed": 15, "end": 30, "lag": 15}, "1": {"committed": 10, "end": 20, "lag": 10}, "2": {"committed": 5, "end": 10, "lag": 5` |
| 5 | consumer_restarted | 2026-12-21T13:22:32.210601Z | `{"pid": 23500, "group": "recovery-demo-group-20261221162224"}` |
| 6 | recovered | 2026-12-21T13:22:58.747666Z | `{"processed": 60, "expected": 60, "offsets": {"committed": 60, "end": 60, "lag": 0}, "per_partition": {"0": {"committed": 30, "end": 30, "lag": 0}, "1": {"committed": 20, "end": 20, "lag": 0}, "2": {"committed": 10, "end` |
| 7 | independent_replay | 2026-12-21T13:23:00.077490Z | `{"group": "recovery-replay-group-20261221162224", "events": 60, "replayed": 60}` |

## Interpretation

- The consumer was hard-killed while the broker kept running, so the test exercises
  broker-backed offset recovery, not a script restart.
- Messages produced during the outage accumulated in the topic (lag grew).
- After restart the consumer resumed from its committed offset and processed them.
- Event ids are unique in SQLite, so any at-least-once redelivery is deduplicated
  instead of double-counted.
