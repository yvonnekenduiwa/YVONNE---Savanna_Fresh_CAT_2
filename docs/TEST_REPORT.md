# Test Report

- Suite: `reports/pytest-results.xml`
- Result: **68 tests, 0 failures, 0 errors, 0 skipped** (5.21 s)

Status meanings: PASSED = behaviour matched expectation. No test was skipped or silenced.

## `tests/test_breach.py`

*Expected:* No alert for one hot reading or a <5 min breach; exactly one confirmation at >=5 min; recovery resolves; out-of-order recovery and watermark-old readings ignored; hysteresis band ignored.

| Test | Expected | Actual | Status |
|---|---|---|---|
| `test_normal_reading_no_incident` | test normal reading no incident | matched expectation | PASSED |
| `test_single_reading_above_threshold_opens_but_no_alert` | test single reading above threshold opens but no alert | matched expectation | PASSED |
| `test_breach_shorter_than_five_minutes_resolves_without_alert` | test breach shorter than five minutes resolves without alert | matched expectation | PASSED |
| `test_breach_sustained_five_minutes_confirms_exactly_once` | test breach sustained five minutes confirms exactly once | matched expectation | PASSED |
| `test_recovery_after_confirmed_breach` | test recovery after confirmed breach | matched expectation | PASSED |
| `test_out_of_order_recovery_does_not_close_incident` | test out of order recovery does not close incident | matched expectation | PASSED |
| `test_hysteresis_band_does_not_resolve` | test hysteresis band does not resolve | matched expectation | PASSED |
| `test_exactly_threshold_is_not_a_breach` | test exactly threshold is not a breach | matched expectation | PASSED |
| `test_duplicate_readings_do_not_double_confirm` | test duplicate readings do not double confirm | matched expectation | PASSED |
| `test_reading_older_than_watermark_does_not_open_incident` | test reading older than watermark does not open incident | matched expectation | PASSED |

## `tests/test_dashboard.py`

*Expected:* All nine pages render through Streamlit AppTest without exceptions; DATA AS OF stamp present; KPIs present; dashboard refresh recorded.

| Test | Expected | Actual | Status |
|---|---|---|---|
| `test_no_exceptions` | test no exceptions | matched expectation | PASSED |
| `test_navigation_has_all_pages` | test navigation has all pages | matched expectation | PASSED |
| `test_every_page_renders_without_exception` | test every page renders without exception | matched expectation | PASSED |
| `test_data_as_of_stamp_present` | test data as of stamp present | matched expectation | PASSED |
| `test_overview_kpis_present` | test overview kpis present | matched expectation | PASSED |
| `test_dashboard_records_observation` | test dashboard records observation | matched expectation | PASSED |

## `tests/test_database.py`

*Expected:* Schema created and fleet seeded; duplicate event_ids ignored; window/notification uniqueness; dashboard observation computes e2e latency; heartbeat upsert.

| Test | Expected | Actual | Status |
|---|---|---|---|
| `test_init_creates_schema_and_seeds_fleet` | test init creates schema and seeds fleet | matched expectation | PASSED |
| `test_insert_raw_event_deduplicates` | test insert raw event deduplicates | matched expectation | PASSED |
| `test_window_unique_per_sensor_and_start` | test window unique per sensor and start | matched expectation | PASSED |
| `test_notification_unique_per_incident_attempt` | test notification unique per incident attempt | matched expectation | PASSED |
| `test_observe_visible_events_computes_e2e_latency` | test observe visible events computes e2e latency | matched expectation | PASSED |
| `test_heartbeat_upsert` | test heartbeat upsert | matched expectation | PASSED |

## `tests/test_notifier.py`

*Expected:* Provider selection (sandbox vs simulation); request construction; API failure recorded; retry on network error; API key never stored; one notification per incident; message content.

| Test | Expected | Actual | Status |
|---|---|---|---|
| `test_provider_selection_simulation_without_credentials` | test provider selection simulation without credentials | matched expectation | PASSED |
| `test_provider_selection_simulation_without_recipient` | test provider selection simulation without recipient | matched expectation | PASSED |
| `test_provider_selection_real_sandbox_when_configured` | test provider selection real sandbox when configured | matched expectation | PASSED |
| `test_api_request_construction_and_success` | test api request construction and success | matched expectation | PASSED |
| `test_api_failure_is_recorded` | test api failure is recorded | matched expectation | PASSED |
| `test_network_error_retried_then_failed` | test network error retried then failed | matched expectation | PASSED |
| `test_no_credential_leak_in_response` | test no credential leak in response | matched expectation | PASSED |
| `test_notify_incident_records_notification_and_prevents_duplicates` | test notify incident records notification and prevents duplicates | matched expectation | PASSED |
| `test_message_contains_room_and_incident` | test message contains room and incident | matched expectation | PASSED |

## `tests/test_pipeline.py`

*Expected:* Events persisted; duplicates not double counted; invalid rejected; window emitted after watermark; late event recorded not restated; breach confirmed after 5 min and notified once; short breach no alert; recovery resolved; restart does not duplicate incidents.

| Test | Expected | Actual | Status |
|---|---|---|---|
| `test_normal_event_persisted` | test normal event persisted | matched expectation | PASSED |
| `test_duplicate_event_not_counted_twice` | test duplicate event not counted twice | matched expectation | PASSED |
| `test_invalid_event_rejected` | test invalid event rejected | matched expectation | PASSED |
| `test_window_emitted_after_watermark_advances` | test window emitted after watermark advances | matched expectation | PASSED |
| `test_late_event_recorded_not_restated` | test late event recorded not restated | matched expectation | PASSED |
| `test_breach_confirmed_after_five_minutes_and_notified_once` | test breach confirmed after five minutes and notified once | matched expectation | PASSED |
| `test_short_breach_no_alert` | test short breach no alert | matched expectation | PASSED |
| `test_recovery_after_confirmed_breach` | test recovery after confirmed breach | matched expectation | PASSED |
| `test_incident_does_not_duplicate_across_restore` | test incident does not duplicate across restore | matched expectation | PASSED |

## `tests/test_schema.py`

*Expected:* Event contract accepted/normalised; every malformed variant rejected with a reason.

| Test | Expected | Actual | Status |
|---|---|---|---|
| `test_valid_event_normalises_timestamps_to_utc` | test valid event normalises timestamps to utc | matched expectation | PASSED |
| `test_nairobi_offset_converted_to_utc` | test nairobi offset converted to utc | matched expectation | PASSED |
| `test_missing_required_field_rejected[event_id]` | test missing required field rejected | matched expectation | PASSED |
| `test_missing_required_field_rejected[event_time]` | test missing required field rejected | matched expectation | PASSED |
| `test_missing_required_field_rejected[sensor_id]` | test missing required field rejected | matched expectation | PASSED |
| `test_missing_required_field_rejected[temperature_celsius]` | test missing required field rejected | matched expectation | PASSED |
| `test_non_numeric_temperature_rejected` | test non numeric temperature rejected | matched expectation | PASSED |
| `test_impossible_temperature_rejected` | test impossible temperature rejected | matched expectation | PASSED |
| `test_bad_event_time_rejected` | test bad event time rejected | matched expectation | PASSED |
| `test_future_event_time_rejected` | test future event time rejected | matched expectation | PASSED |
| `test_humidity_out_of_range_rejected` | test humidity out of range rejected | matched expectation | PASSED |
| `test_non_object_payload_rejected` | test non object payload rejected | matched expectation | PASSED |
| `test_unknown_event_type_marked_unknown` | test unknown event type marked unknown | matched expectation | PASSED |

## `tests/test_simulator.py`

*Expected:* Valid, deterministic events; duplicates, disorder, lateness and invalid payloads are actually generated.

| Test | Expected | Actual | Status |
|---|---|---|---|
| `test_generated_events_are_valid_and_have_required_fields` | test generated events are valid and have required fields | matched expectation | PASSED |
| `test_deterministic_with_same_seed` | test deterministic with same seed | matched expectation | PASSED |
| `test_duplicates_are_exact_copies` | test duplicates are exact copies | matched expectation | PASSED |
| `test_out_of_order_events_are_delivered_later` | test out of order events are delivered later | matched expectation | PASSED |
| `test_late_events_have_old_timestamps` | test late events have old timestamps | matched expectation | PASSED |
| `test_invalid_payloads_can_be_generated` | test invalid payloads can be generated | matched expectation | PASSED |
| `test_iter_time_range_inclusive` | test iter time range inclusive | matched expectation | PASSED |

## `tests/test_windows.py`

*Expected:* Epoch-aligned 5-min windows; correct avg/min/max/count; out-of-order within lateness included; late-after-close excluded and recorded; duplicates dropped; sensors independent; restore works.

| Test | Expected | Actual | Status |
|---|---|---|---|
| `test_window_alignment` | test window alignment | matched expectation | PASSED |
| `test_aggregate_avg_min_max_count` | test aggregate avg min max count | matched expectation | PASSED |
| `test_out_of_order_within_lateness_is_included` | test out of order within lateness is included | matched expectation | PASSED |
| `test_late_event_after_close_is_recorded_not_aggregated` | test late event after close is recorded not aggregated | matched expectation | PASSED |
| `test_duplicate_event_id_dropped` | test duplicate event id dropped | matched expectation | PASSED |
| `test_sensors_are_independent` | test sensors are independent | matched expectation | PASSED |
| `test_restore_rebuilds_state_without_emitting` | test restore rebuilds state without emitting | matched expectation | PASSED |
| `test_empty_window_never_emitted` | test empty window never emitted | matched expectation | PASSED |

## Integration tests (require the running broker)

| Test | Expected | Actual | Status | Evidence |
|---|---|---|---|---|
| Consumer kill / restart recovery | no loss, no double count, lag drains | produced 60, processed 60, duplicates 0, lag 30 -> 0 | PASSED | `reports/recovery_test_report.md`, `evidence/12_recovery_summary.txt` |
| Independent replay group | all events replayed from earliest | 60 / 60 | PASSED | `reports/recovery_test_report.md` |
| End-to-end latency | p50/p95 computed from real samples | p50 91 ms, p95 147 ms, n 180 | PASSED | `reports/latency_report.md`, `evidence/13_latency_summary.txt` |
| Pipeline latency (event to DB) | < end-to-end | p50 16 ms, p95 23 ms | PASSED | `reports/latency_result.json` |

## Manual / exploratory checks

| Check | Expected | Actual | Status |
|---|---|---|---|
| Kafka 4.4 starts natively on Windows (KRaft, no Docker) | broker listens on 9092 and serves topics | verified repeatedly across restarts | PASSED |
| Producer offset evidence | broker-acknowledged end offsets equal events sent | 897 = 897 and 894 = 894 in controlled runs | PASSED |
| Dashboard in a real browser | no exceptions, no framework chrome, correct °C | all nine pages rendered; toolbar/menu/footer absent; no `Â` in text | PASSED |
| Africa's Talking sandbox credential | API key accepted without sending an SMS | HTTP 400 'provide the phone numbers' (authenticated) | PASSED (delivery not testable) |
| SMS notification record | one notification per confirmed incident | 1 notification for the confirmed M-118 incident | PASSED |

## Known gaps

- Real SMS delivery to a handset is not testable from the sandbox (and no recipient number was invented).
- Kafka on Windows is not an officially supported platform; it worked reliably here but is documented as a risk.
