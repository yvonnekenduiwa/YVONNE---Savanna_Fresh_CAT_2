# End-to-End Latency Report

- Run started: 2026-12-21T13:22:13.053483Z
- Run finished: 2026-12-21T13:22:14.882223Z
- Definition: e2e = dashboard_observed_at - event_time; pipeline = db_write_time - event_time
- Dashboard observation interval: 1.0 s
- Topic: cold-chain-latency-test-20261221162212 · group: latency-demo-group-20261221162212 · database: data/latency_test.db

## Results (milliseconds)

| Metric | n | min | p50 | p95 | avg | max |
|---|---|---|---|---|---|---|
| End-to-end (event -> dashboard) | 180 | 1,402 | 1,448 | 1,487 | 1,461 | 1,604 |
| Pipeline (event -> DB write) | 180 | 1,022 | 1,061 | 1,147 | 1,080 | 1,265 |
| Queue (ingestion -> processing) | 180 | 1,022 | 1,061 | 1,146 | 1,079 | 1,265 |

## Methodology

1. A unique topic and a dedicated stream-consumer process (the real consumer code)
   are started against a dedicated database.
2. A clean burst of live events with current timestamps is produced.
3. The consumer records event_time, ingestion_time, processing_time and db_write_time
   for every event.
4. Dashboard availability is recorded by the dashboard data-access layer
   (`observe_visible_events`), called every second by this harness - the exact
   function the Streamlit dashboard calls on each refresh.
5. Percentiles use linear interpolation on the sorted samples.

## Limitations

- Dashboard availability is quantised by the poll interval (1 s here, 5 s in the
  live dashboard), so e2e latency is over-estimated by at most one interval.
- Samples come from a local single-node broker and a local SQLite database; they
  describe this machine, not a production deployment.
- Latency includes producer batching (linger) and the consumer poll interval.
