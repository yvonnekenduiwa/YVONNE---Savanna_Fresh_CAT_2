# Operations Note - Savanna Fresh Cold-Chain Monitoring

*One page. Topic: `cold-chain-temperature-events` (3 partitions, key = sensor_id),
consumer group `cold-chain-processor`, SQLite `data/coldchain.db`.*

## If the broker fails

The Kafka broker is the durable centre of the pipeline. Producers and consumers
lose their connection and retry automatically (kafka-python reconnects); the
dashboard keeps serving the last data written to SQLite and shows
**Broker ERROR** plus the age of the data in the `DATA AS OF` strip. No data is
lost: every event acknowledged to the producer (`acks=all`) is on disk in
`data/kafka-logs`, and a broker restart reloads it (KRaft recovers from an
unclean stop). During an outage, producers retry and the consumer lag simply
stops moving.

## If the consumer fails

Events keep accumulating in the topic (the producer and broker are unaffected).
The lag grows and the dashboard shows **Consumer STOPPED** together with the
last heartbeat. Nothing is lost and nothing is half-written: the consumer
commits its SQLite transaction *before* committing the Kafka offset.

## How events are retained

Kafka keeps events for 7 days (`log.retention.hours=168`) in the project's
`data/kafka-logs` directory, regardless of whether anyone consumed them.
Consumer positions live in Kafka's internal `__consumer_offsets` topic, so they
survive consumer restarts and are shared by every instance in the group.

## How the consumer resumes

On restart the consumer rejoins the group, is assigned partitions, and resumes
from the **last committed offset** - not from the beginning and not from the
end. It also rebuilds its in-memory window and breach state from the last
30 minutes of `raw_events`, so a window spanning the restart is not split.

## How replay is performed

Replay means resetting a group's offsets and re-reading history (the log is
immutable):

```powershell
# stop the consumer, then either
python -m app.manage reset-offsets          # same group back to earliest
# or start a separate group that reads from the beginning
python -m app.consumer.run_consumer --group cold-chain-replay --topic cold-chain-temperature-events
```

Because all sink writes are idempotent, replaying into the same database does
not double-count anything. The recovery test's `recovery-replay-group` step is a
working example.

## How duplicates are controlled

At-least-once delivery means a crash after the DB commit but before the offset
commit replays a few events. They are neutralised by unique keys:
`raw_events.event_id`, `(sensor_id, window_start)` in `window_aggregates`,
`(storage_room_id, started_at)` for incidents and
`(incident_id, channel, attempt_no)` for notifications. Replayed events are
also logged in `duplicate_events` so the dashboard can show how many were
dropped, and an SMS is never sent twice for one incident.

## Restoring the system after a failure

1. `scripts\start_system.ps1` - restarts anything that is down (safe to re-run;
   already-running services are left alone).
2. Verify on the dashboard: broker, producer and consumer **RUNNING**, lag
   falling, freshness a few seconds.
3. If the database was corrupted (rare), restore `data\coldchain.db` from backup
   and replay the topic from the earliest offset.
4. `scripts\stop_system.ps1` stops only the processes this project started.

*Evidence that this works: `reports\recovery_test_report.md` (consumer killed
mid-stream, 30 events produced during downtime, lag 30 -> 0 after restart, 60/60
events processed, 0 double counts).*
