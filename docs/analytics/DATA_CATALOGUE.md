# Data catalogue

Generated from the built warehouse and the model headers. Types are SQLite affinities.

## `brz_branches` - bronze, rebuild

Branch reference data.

| Column | Type |
|---|---|
| branch_id | TEXT |
| branch_name | TEXT |
| city | TEXT |

## `brz_consumer_offsets` - bronze, rebuild

Offsets committed by the stream processor, used for advisory checks only.

| Column | Type |
|---|---|
| id | INT |
| group_id | TEXT |
| topic | TEXT |
| partition | INT |
| offset | INT |
| logged_at | TEXT |
| note | TEXT |

## `brz_duplicate_events` - bronze, rebuild

Duplicate deliveries of an event_id already accepted; never counted twice.

| Column | Type |
|---|---|
| event_id | TEXT |
| seen_at | TEXT |
| kafka_partition | INT |
| kafka_offset | INT |

## `brz_incidents` - bronze, rebuild

Temperature-breach incident episodes (OPEN, CONFIRMED, RESOLVED).

| Column | Type |
|---|---|
| incident_id | TEXT |
| storage_room_id | TEXT |
| sensor_id | TEXT |
| started_at | TEXT |
| last_breach_at | TEXT |
| confirmed_at | TEXT |
| resolved_at | TEXT |
| peak_temperature | REAL |
| status | TEXT |
| breach_seconds | REAL |
| resolution_reason | TEXT |

## `brz_late_events` - bronze, rebuild

Events that arrived after their window was emitted - a subset of accepted events.

| Column | Type |
|---|---|
| id | INT |
| event_id | TEXT |
| sensor_id | TEXT |
| event_time | TEXT |
| arrived_at | TEXT |
| window_start | TEXT |
| reason | TEXT |

## `brz_latency_measurements` - bronze, rebuild

End-to-end and pipeline latency samples, one per processed event.

| Column | Type |
|---|---|
| event_id | TEXT |
| event_time | TEXT |
| ingestion_time | TEXT |
| processing_time | TEXT |
| db_write_time | TEXT |
| dashboard_observed_at | TEXT |
| mode | TEXT |
| pipeline_latency_ms | REAL |
| e2e_latency_ms | REAL |

## `brz_notifications` - bronze, rebuild

SMS notification attempts, retries numbered, with honest delivery status.

| Column | Type |
|---|---|
| notification_id | TEXT |
| incident_id | TEXT |
| channel | TEXT |
| status | TEXT |
| provider | TEXT |
| recipient | TEXT |
| message | TEXT |
| api_status | TEXT |
| response | TEXT |
| attempted_at | TEXT |
| completed_at | TEXT |
| error | TEXT |
| attempt_no | INT |

## `brz_raw_events` - bronze, rebuild

Raw sensor events exactly as accepted by the operational pipeline (deduplicated by event_id).

| Column | Type |
|---|---|
| event_id | TEXT |
| sensor_id | TEXT |
| storage_room_id | TEXT |
| branch_id | TEXT |
| event_time | TEXT |
| ingestion_time | TEXT |
| received_time | TEXT |
| temperature_celsius | REAL |
| humidity_percentage | REAL |
| event_type | TEXT |
| is_simulated | INT |
| mode | TEXT |
| kafka_partition | INT |
| kafka_offset | INT |
| payload | TEXT |

## `brz_rejected_events` - bronze, rebuild

Events that failed validation, with the reason and the raw payload.

| Column | Type |
|---|---|
| id | INT |
| received_time | TEXT |
| error | TEXT |
| raw_payload | TEXT |

## `brz_sensors` - bronze, rebuild

Sensor reference data (current configuration).

| Column | Type |
|---|---|
| sensor_id | TEXT |
| storage_room_id | TEXT |
| sensor_type | TEXT |
| installed_at | TEXT |

## `brz_storage_rooms` - bronze, rebuild

Storage-room reference data (current configuration).

| Column | Type |
|---|---|
| storage_room_id | TEXT |
| branch_id | TEXT |
| room_name | TEXT |
| target_min_c | REAL |
| target_max_c | REAL |
| capacity_litres | INT |

## `brz_window_aggregates` - bronze, rebuild

Five-minute event-time tumbling-window aggregates emitted by the stream processor.

| Column | Type |
|---|---|
| window_id | TEXT |
| sensor_id | TEXT |
| storage_room_id | TEXT |
| window_start | TEXT |
| window_end | TEXT |
| avg_temperature | REAL |
| min_temperature | REAL |
| max_temperature | REAL |
| readings | INT |
| late_events | INT |
| emitted_at | TEXT |

## `dim_date` - gold, rebuild

Static calendar dimension covering 2024-01-01 to 2027-12-31 (all demo data).

| Column | Type |
|---|---|
| date_key | INT |
| date | (none) |
| year | INT |
| month | INT |
| day | INT |
| week | INT |
| is_weekend | (none) |
| year_month | (none) |

## `dim_rule` - gold, rebuild

Business-alert rule versions recorded at each build (threshold, sustain period, window, lateness), with the current version flagged.

| Column | Type |
|---|---|
| rule_key | (none) |
| rule_id | TEXT |
| temperature_threshold_c | REAL |
| breach_sustain_seconds | INT |
| window_seconds | INT |
| allowed_out_of_orderness_seconds | INT |
| effective_from | TEXT |
| is_current | (none) |

## `stg_commercial_sales` - silver, upsert

SYNTHETIC daily sales with the two formal Gross Profit definitions. Logistics cost is allocated monthly/30 per day - an explicit assumption, not an actual daily figure.

| Column | Type |
|---|---|
| sale_date | (none) |
| branch_id | (none) |
| product_id | (none) |
| product_name | (none) |
| category | (none) |
| supplier_id | (none) |
| units | (none) |
| revenue | (none) |
| cogs | (none) |
| gross_profit_commercial | (none) |
| logistics_cost_allocated | (none) |
| spoilage_value | (none) |
| gross_profit_finance | (none) |

## `stg_products` - silver, upsert

Product master from the SYNTHETIC reference data.

| Column | Type |
|---|---|
| product_id | (none) |
| product_name | (none) |
| category | (none) |
| supplier_id | (none) |
| unit_cost | (none) |
| unit_price | (none) |

## `stg_suppliers` - silver, rebuild

Supplier versions from the SYNTHETIC reference data, oldest first (feeds SCD2).

| Column | Type |
|---|---|
| supplier_id | (none) |
| supplier_name | (none) |
| county | (none) |
| certification | (none) |
| valid_from | (none) |
| valid_to | (none) |

## `dim_branch` - gold, upsert

Branch dimension with a deterministic surrogate key (row_number over branch_id).

| Column | Type |
|---|---|
| branch_key | (none) |
| branch_id | TEXT |
| branch_name | TEXT |
| city | TEXT |

## `dim_product` - gold, upsert

Product dimension from the SYNTHETIC reference data.

| Column | Type |
|---|---|
| product_key | (none) |
| product_id | (none) |
| product_name | (none) |
| category | (none) |
| supplier_id | (none) |
| unit_cost | (none) |
| unit_price | (none) |

## `dim_sensor` - gold, scd2

Sensor dimension with SCD2 history (room assignment and sensor type).

| Column | Type |
|---|---|
| sensor_key | INTEGER |
| sensor_id | (none) |
| storage_room_id | (none) |
| sensor_type | (none) |
| valid_from | TEXT |
| valid_to | TEXT |
| is_current | INTEGER |
| version | INTEGER |
| change_hash | TEXT |

## `dim_storage_room` - gold, scd2

Storage-room dimension with SCD2 history (target range, capacity, name, branch).

| Column | Type |
|---|---|
| storage_room_key | INTEGER |
| storage_room_id | (none) |
| branch_id | (none) |
| room_name | (none) |
| target_min_c | (none) |
| target_max_c | (none) |
| capacity_litres | (none) |
| valid_from | TEXT |
| valid_to | TEXT |
| is_current | INTEGER |
| version | INTEGER |
| change_hash | TEXT |

## `dim_supplier` - gold, scd2

Farmer/supplier dimension with SCD2 history - the dimension explicitly named in the Assignment 1 brief. Source data is SYNTHETIC.

| Column | Type |
|---|---|
| supplier_key | INTEGER |
| supplier_id | (none) |
| supplier_name | (none) |
| county | (none) |
| certification | (none) |
| valid_from | TEXT |
| valid_to | TEXT |
| is_current | INTEGER |
| version | INTEGER |
| change_hash | TEXT |

## `stg_events` - silver, upsert

Conformed sensor events with room context and a late-arrival flag.

| Column | Type |
|---|---|
| event_id | TEXT |
| sensor_id | TEXT |
| storage_room_id | TEXT |
| room_name | TEXT |
| branch_id | TEXT |
| branch_name | TEXT |
| event_time | TEXT |
| ingestion_time | TEXT |
| received_time | TEXT |
| temperature_celsius | REAL |
| humidity_percentage | REAL |
| event_type | TEXT |
| is_simulated | INT |
| mode | TEXT |
| is_late | (none) |
| event_date | (none) |

## `stg_incident_states` - silver, upsert

Incident episodes with derived duration and state flags.

| Column | Type |
|---|---|
| incident_id | TEXT |
| storage_room_id | TEXT |
| sensor_id | TEXT |
| started_at | TEXT |
| last_breach_at | TEXT |
| confirmed_at | TEXT |
| resolved_at | TEXT |
| peak_temperature | REAL |
| status | TEXT |
| breach_seconds | REAL |
| resolution_reason | (none) |
| is_confirmed | (none) |
| is_resolved | (none) |
| duration_minutes | (none) |

## `stg_latency` - silver, upsert

Latency samples with an observation flag for the dashboard-measured end-to-end path.

| Column | Type |
|---|---|
| event_id | TEXT |
| event_time | TEXT |
| ingestion_time | TEXT |
| processing_time | TEXT |
| dashboard_observed_at | TEXT |
| mode | TEXT |
| pipeline_latency_ms | REAL |
| e2e_latency_ms | REAL |
| dashboard_observed | (none) |

## `stg_notifications` - silver, upsert

Notification attempts with the recipient masked - a governance control, never the full phone number.

| Column | Type |
|---|---|
| notification_id | TEXT |
| incident_id | TEXT |
| channel | TEXT |
| status | TEXT |
| provider | TEXT |
| recipient_masked | (none) |
| attempted_at | TEXT |
| completed_at | TEXT |
| attempt_no | INT |
| delivered | (none) |

## `stg_windows` - silver, upsert

Emitted window aggregates with room and branch context.

| Column | Type |
|---|---|
| window_id | TEXT |
| sensor_id | TEXT |
| storage_room_id | TEXT |
| room_name | TEXT |
| branch_id | TEXT |
| window_start | TEXT |
| window_end | TEXT |
| avg_temperature | REAL |
| min_temperature | REAL |
| max_temperature | REAL |
| readings | INT |
| late_events | INT |
| emitted_at | TEXT |
| window_date | (none) |

## `fact_commercial_sales` - gold, upsert

SYNTHETIC daily sales fact with product, branch and point-in-time supplier keys, carrying both Gross Profit definitions.

| Column | Type |
|---|---|
| sale_date | (none) |
| date_key | INT |
| branch_id | (none) |
| product_id | (none) |
| branch_key | (none) |
| product_key | (none) |
| supplier_key | INT |
| units | (none) |
| revenue | (none) |
| cogs | (none) |
| gross_profit_commercial | (none) |
| logistics_cost_allocated | (none) |
| spoilage_value | (none) |
| gross_profit_finance | (none) |

## `fact_incident` - gold, upsert

Incident episodes at incident grain with point-in-time dimension keys.

| Column | Type |
|---|---|
| incident_id | TEXT |
| started_at | TEXT |
| confirmed_at | TEXT |
| resolved_at | TEXT |
| date_key | INT |
| storage_room_key | INT |
| sensor_key | INT |
| status | TEXT |
| peak_temperature | REAL |
| breach_seconds | REAL |
| duration_minutes | (none) |
| is_confirmed | (none) |
| is_resolved | (none) |

## `fact_latency` - gold, upsert

Latency samples at event grain (pipeline and end-to-end measures).

| Column | Type |
|---|---|
| event_id | TEXT |
| event_time | TEXT |
| date_key | INT |
| mode | TEXT |
| pipeline_latency_ms | REAL |
| e2e_latency_ms | REAL |
| dashboard_observed | (none) |

## `fact_notification` - gold, upsert

Notification attempts at attempt grain, with the recipient masked.

| Column | Type |
|---|---|
| notification_id | TEXT |
| incident_id | TEXT |
| date_key | INT |
| channel | TEXT |
| status | TEXT |
| provider | TEXT |
| recipient_masked | (none) |
| attempted_at | TEXT |
| completed_at | TEXT |
| attempt_no | INT |
| delivered | (none) |

## `fact_temperature_event` - gold, upsert

Temperature events at event grain with point-in-time dimension keys and target-range evaluation from the SCD2 room version.

| Column | Type |
|---|---|
| event_id | TEXT |
| event_time | TEXT |
| event_date | (none) |
| date_key | INT |
| storage_room_key | INT |
| sensor_key | INT |
| branch_key | (none) |
| temperature_celsius | REAL |
| humidity_percentage | REAL |
| is_late | (none) |
| mode | TEXT |
| in_target_range | (none) |

## `fact_window_aggregate` - gold, upsert

Window aggregates at sensor-window grain with point-in-time dimension keys.

| Column | Type |
|---|---|
| window_id | TEXT |
| window_start | TEXT |
| window_date | (none) |
| date_key | INT |
| storage_room_key | INT |
| sensor_key | INT |
| branch_key | (none) |
| avg_temperature | REAL |
| min_temperature | REAL |
| max_temperature | REAL |
| readings | INT |
| late_events | INT |

## `mart_alert_performance` - gold, rebuild

Daily alert performance from incidents and notifications. Alert precision is an approximation (confirmed incidents / delivered alert attempts on the same day); MTTA is added in P5 when acknowledgement is captured.

| Column | Type |
|---|---|
| day | (none) |
| incidents_opened | (none) |
| incidents_confirmed | (none) |
| incidents_resolved | (none) |
| alert_attempts | (none) |
| alerts_delivered | (none) |
| alerts_failed | (none) |
| avg_breach_seconds | (none) |
| avg_duration_minutes | (none) |
| alert_precision_approx | (none) |

## `mart_excursion_exposure` - gold, rebuild

Room-day excursion exposure in degree-minutes outside the target range, time-weighted like mart_room_health_daily. The KES conversion of a degree-minute is an explicit assumption in the ROI model, not a measured value.

| Column | Type |
|---|---|
| date_key | INT |
| storage_room_key | INT |
| excursion_degree_minutes | (none) |
| excursion_minutes | (none) |

## `mart_room_health_daily` - gold, rebuild

Room-day health with time-weighted in-range minutes. Each reading is weighted by the gap to the next reading per sensor, capped at 15 minutes (last reading 5 minutes) - an approximation, documented in DATA_MODEL.md.

| Column | Type |
|---|---|
| date_key | INT |
| date | (none) |
| storage_room_key | INT |
| room_name | (none) |
| branch_id | (none) |
| capacity_litres | (none) |
| readings | (none) |
| monitored_minutes | (none) |
| in_range_minutes | (none) |
| compliance_pct | (none) |
| in_range_litre_minutes | (none) |
| monitored_litre_minutes | (none) |
