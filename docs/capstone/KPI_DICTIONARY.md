# KPI Dictionary - Savanna Fresh CAT 2

Generated from `metrics/metrics.yml` (`python -m app.analytics.metrics dictionary`).
Do not edit by hand. Every certified metric is reconciled to its underlying facts by the test suite.

## Certified metrics

| ID | KPI | Definition | Formula (SQL aggregate) | Grain | Dimensions | Owner | Target |
|---|---|---|---|---|---|---|---|
| M-01 | Safe Stock-Hours % | Capacity-weighted share of monitored stock-hours kept within the room target range. North Star candidate. | `100.0 * SUM(in_range_litre_minutes) / NULLIF(SUM(monitored_litre_minutes), 0)` | room_day | date, branch_id, room_name | Operations Lead | >= 95% |
| M-02 | Cold-Chain Compliance Rate | Share of monitored room-minutes inside the room target temperature range. | `100.0 * SUM(in_range_minutes) / NULLIF(SUM(monitored_minutes), 0)` | room_day | date, branch_id, room_name | Operations Lead | >= 95% |
| M-03 | Excursion Minutes | Total minutes outside the target range. | `SUM(excursion_minutes)` | room_day | date_key, storage_room_key | Operations Lead | minimise |
| M-04 | Confirmed Breach Incidents | Count of incidents that reached CONFIRMED status. | `SUM(is_confirmed)` | incident | date_key, storage_room_key, status | Operations Lead | investigate every incident |
| M-05 | Alert Precision | Confirmed incidents as a share of alert attempts on the same day (approximate - see limitations). | `100.0 * SUM(incidents_confirmed) / NULLIF(SUM(alert_attempts), 0)` | day | day | Operations Lead | >= 80% |
| M-06 | Mean Time to Acknowledge (MTTA) | Average minutes between incident confirmation and the first operator acknowledgement. | `AVG((julianday(acknowledged_at) - julianday(confirmed_at)) * 1440.0)` | incident | date_key, storage_room_key | Operations Lead | minimise |
| M-07 | Mean Time to Resolve | Average minutes between confirmation and resolution of an incident. | `AVG((julianday(resolved_at) - julianday(confirmed_at)) * 1440.0)` | incident | date_key | Operations Lead | minimise |
| M-10 | Average End-to-End Latency | Average measured event-to-dashboard latency in milliseconds. Includes dashboard-observation delay from periods when the dashboard was not running; percentile figures are in the operational System health page. | `AVG(e2e_latency_ms)` | event | date_key, mode | Data Engineer | p95 < 2 s during live operation |
| M-11 | Late Event Rate | Share of accepted events that arrived after their window closed. | `100.0 * SUM(is_late) / NULLIF(COUNT(*), 0)` | event | event_date | Data Engineer | monitor |
| M-12 | Duplicate Deliveries | Count of duplicate Kafka deliveries that were recorded and not stored twice. | `COUNT(*)` | delivery | - | Data Engineer | monitor |
| M-13 | Rejected Events | Count of events that failed validation and were quarantined with a reason. | `COUNT(*)` | event | - | Data Engineer | monitor |
| M-14 | Gross Profit - Commercial | Revenue minus cost of goods sold - the Sales team definition. | `SUM(gross_profit_commercial)` | sale | date_key, branch_key | Finance Lead | positive |
| M-15 | Gross Profit - Finance | Revenue minus COGS minus logistics minus spoilage - the Finance team definition. The difference from M-14 is exactly those two cost lines. | `SUM(gross_profit_finance)` | sale | date_key, branch_key | Finance Lead | positive |
| M-16 | Spoilage Rate | Spoilage value as a percentage of revenue (SYNTHETIC commercial data). | `100.0 * SUM(spoilage_value) / NULLIF(SUM(revenue), 0)` | sale | date_key | Finance Lead | < 5% |
| M-17 | Excursion Degree-Minutes | Temperature severity outside the target range - degree-minutes. The KES conversion is an explicit ROI assumption, not part of this metric. | `SUM(excursion_degree_minutes)` | room_day | date_key, storage_room_key | Operations Lead | minimise |
| M-19 | Mean Detection Latency | Average minutes between breach start and confirmation. | `AVG((julianday(confirmed_at) - julianday(started_at)) * 1440.0)` | incident | date_key | Operations Lead | minimise |

## Planned metrics (not yet computable)

| ID | KPI | Why planned |
|---|---|---|
| M-08 | Sensor Availability | Requires a supporting hourly sensor-health model; planned after CP-03. |
| M-09 | Data Freshness | Meaningless for a historical demo dataset; freshness is enforced as warehouse parity in the DQ suite instead. |
| M-18 | Dashboard Adoption (WAU) | Requires session/user tracking; planned with the adoption work in P5. |

## Notes

- Ratio metrics are always re-aggregated from source rows, never averaged from pre-aggregated ratios.
- Gross Profit is deliberately defined twice: Commercial (Revenue − COGS) and Finance (Revenue − COGS − Logistics − Spoilage). The difference between them is exactly the two cost lines.
- All commercial values come from SYNTHETIC reference data and are not Savanna Fresh actuals.
