# Analytical Data Model - Savanna Fresh CAT 2

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Status:** implemented (Phase P1, Task T-101)
**Companion documents:** `docs/capstone/TARGET_ARCHITECTURE.md`, `docs/analytics/LINEAGE.md`, `docs/analytics/DATA_CATALOGUE.md`

## 1. Purpose

This document defines the analytical warehouse built beside the existing cold-chain monitoring system: the layers, the models, the grain of every table, the key strategy, the SCD2 design and the documented approximations. It is the design the ELT runner (`app/analytics/`) implements.

## 2. Layered design

| Layer | Prefix | Purpose | Materialisation |
|---|---|---|---|
| Bronze | `brz_` | Faithful copies of the operational tables from a read-only snapshot | Full rebuild |
| Silver | `stg_` | Conformed, typed, deduplicated, business-keyed data (plus synthetic commercial data) | Upsert or rebuild |
| Gold | `dim_`, `fact_`, `mart_` | Star schema and business marts | SCD2, upsert or rebuild |

The operational database `data/coldchain.db` is read-only; the warehouse is a separate `data/analytics.db`. Extraction, snapshotting and idempotency are defined in Report 003 v1.1 sections 8.11-8.12.

## 3. Model inventory

38 models: 13 Bronze, 9 Silver, 16 Gold.

### Bronze (13) - full rebuild

| Model | Source table |
|---|---|
| brz_raw_events | raw_events |
| brz_window_aggregates | window_aggregates |
| brz_incidents | incidents |
| brz_notifications | notifications |
| brz_latency_measurements | latency_measurements |
| brz_rejected_events | rejected_events |
| brz_duplicate_events | duplicate_events |
| brz_late_events | late_events |
| brz_alert_acknowledgements | alert_acknowledgements |
| brz_branches | branches |
| brz_storage_rooms | storage_rooms |
| brz_sensors | sensors |
| brz_consumer_offsets | consumer_offsets_log |

### Silver (9)

| Model | Materialisation | Natural key | Notes |
|---|---|---|---|
| stg_events | upsert | event_id | Room/branch context, `is_late` flag, event date |
| stg_windows | upsert | window_id | Window aggregates with room and branch |
| stg_incident_states | upsert | incident_id | Derived duration and state flags |
| stg_notifications | upsert | notification_id | Recipient **masked** (governance control) |
| stg_latency | upsert | event_id | Pipeline and end-to-end latency |
| stg_acknowledgements | upsert | incident_id | Operator acknowledgement (MTTA source) |
| stg_suppliers | rebuild | - | Supplier versions, oldest first (SYNTHETIC) |
| stg_products | upsert | product_id | Product master (SYNTHETIC) |
| stg_commercial_sales | upsert | sale_date, branch_id, product_id | Both Gross Profit definitions (SYNTHETIC) |

### Gold (16)

| Model | Materialisation | Key / grain | Notes |
|---|---|---|---|
| dim_date | rebuild | date_key (YYYYMMDD) | Static calendar 2024-01-01 to 2027-12-31 (1,461 rows) |
| dim_branch | upsert | branch_id | Surrogate `branch_key` by row_number |
| dim_storage_room | **SCD2** | storage_room_id | Tracked: branch, name, target range, capacity |
| dim_sensor | **SCD2** | sensor_id | Tracked: room assignment, sensor type |
| dim_supplier | **SCD2** | supplier_id | Tracked: name, county, certification; `effective_from` = source `valid_from` |
| dim_product | upsert | product_id | Surrogate `product_key` |
| dim_rule | rebuild | rule_key | Alert rule versions recorded per build |
| fact_temperature_event | upsert | event_id | Event grain; point-in-time room/sensor keys |
| fact_window_aggregate | upsert | window_id | Sensor-window grain |
| fact_incident | upsert | incident_id | Incident grain |
| fact_notification | upsert | notification_id | Attempt grain |
| fact_latency | upsert | event_id | Event grain |
| fact_commercial_sales | upsert | sale_date, branch_id, product_id | Daily sales grain (SYNTHETIC) |
| mart_room_health_daily | rebuild | date_key, storage_room_key | Time-weighted compliance |
| mart_alert_performance | rebuild | day | Incidents and alert attempts |
| mart_excursion_exposure | rebuild | date_key, storage_room_key | Degree-minutes outside range |

## 4. Star schema

```mermaid
graph LR
    dim_branch --> dim_storage_room
    dim_storage_room --> fact_temperature_event
    dim_sensor --> fact_temperature_event
    dim_date --> fact_temperature_event
    dim_rule --> fact_window_aggregate
    dim_supplier --> dim_product
    dim_product --> fact_commercial_sales
    dim_supplier --> fact_commercial_sales
    dim_branch --> fact_commercial_sales
    dim_date --> fact_commercial_sales
    fact_temperature_event --> mart_room_health_daily
    fact_temperature_event --> mart_excursion_exposure
    fact_incident --> mart_alert_performance
    fact_notification --> mart_alert_performance
```

![Star schema: the temperature and commercial constellations](docs/figures/cat2_star_schema.png)

## 5. Dimension design

| Dimension | Surrogate key | SCD2 tracked attributes | Source |
|---|---|---|---|
| dim_date | date_key | - | Generated |
| dim_branch | branch_key | - | branches |
| dim_storage_room | storage_room_key | branch_id, room_name, target_min_c, target_max_c, capacity_litres | storage_rooms |
| dim_sensor | sensor_key | storage_room_id, sensor_type | sensors |
| dim_supplier | supplier_key | supplier_name, county, certification | ref_suppliers |
| dim_product | product_key | - | ref_products |
| dim_rule | rule_key | - | cfg_business_rules |

## 6. SCD2 design

Implemented by `app/analytics/scd2.py`:

- Each source row carries the natural key and one version of the tracked attributes.
- The tracked-attribute hash is compared with the current row.
- Unchanged: nothing happens (idempotent).
- Changed: the current row is closed (`valid_to`, `is_current = 0`) and a new version is inserted.
- The first version is **open-ended in the past** (`1900-01-01`) so that historical facts can join it; later versions start at the change time.
- Historical source versions already superseded are skipped, so a rebuild never resurrects old versions.
- `dim_supplier` sources `valid_from` from the synthetic supplier file, so its two recorded versions (SUP-03 basic → organic certified) load as real history.

Facts join dimensions **point-in-time** (`event_time` between `valid_from` and `valid_to`), not merely to the current row.

## 7. Fact grains and measures

| Fact | Grain | Measures |
|---|---|---|
| fact_temperature_event | one row per accepted event | temperature, humidity, in-target-range flag, late flag |
| fact_window_aggregate | sensor × window | avg/min/max temperature, readings, late events |
| fact_incident | incident | status, peak, breach seconds, duration |
| fact_notification | notification attempt | status, delivered flag |
| fact_latency | event | pipeline and end-to-end latency |
| fact_commercial_sales | date × branch × product | units, revenue, COGS, logistics, spoilage, two Gross Profit values |

## 8. Gross Profit resolution

The CAT 2 brief names "inconsistent Gross Profit calculations" as a business problem. Two formally defined, distinctly named metrics exist:

- **Gross Profit - Commercial** = Revenue − COGS (the Sales definition).
- **Gross Profit - Finance** = Revenue − COGS − Logistics − Spoilage (the Finance definition).

The difference between them is exactly the logistics plus spoilage lines, so the reconciliation is visible rather than argued about. A future semantic-layer metric will expose both and the bridge between them.

## 9. Documented approximations

1. **Time-weighted minutes:** each reading is weighted by the gap to the next reading per sensor, capped at 15 minutes (last reading 5 minutes). This approximates continuous exposure from discrete samples.
2. **Surrogate keys:** non-SCD dimensions use `ROW_NUMBER()` over the natural key. Deterministic for a given snapshot; adding or removing members can renumber keys, so a full refresh is required after membership changes.
3. **Fact keys:** facts use natural business keys as their primary key (stable under replay) while dimensions use integer surrogates.
4. **Logistics allocation:** monthly branch logistics cost ÷ 30 per day - an explicit assumption, not an actual daily figure.
5. **Alert precision** is an approximation: confirmed incidents ÷ alert attempts on the same day. MTTA needs acknowledgement capture (planned for P5).
6. **Freshness** is checked as warehouse parity with the Bronze source, not wall-clock age, because the demo dataset is historical.

## 10. Synthetic reference data

`data/reference/*.csv`, generated by `scripts/generate_reference_data.py` (seed 42) and labelled SYNTHETIC in every file and in `ref_provenance`:

| File | Content |
|---|---|
| suppliers.csv | 6 suppliers; SUP-03 has two versions for SCD2 |
| products.csv | 12 products mapped to suppliers |
| daily_sales.csv | 60 days × 3 branches × 12 products |
| logistics_costs.csv | Monthly cost per branch |
| spoilage_records.csv | 40 spoilage events |

These are not Savanna Fresh actuals and must never be presented as measured business results.
