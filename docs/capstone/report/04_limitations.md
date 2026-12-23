# 15. Limitations and Future Work

## 15.1 Technical limitations

1. **Simulated data** - no physical sensors, MQTT gateway or hardware.
2. **Single-node Kafka** - durable against process crashes, not disk failure; no replication.
3. **SQLite** - adequate for the demo; a production warehouse would use a columnar or cloud warehouse.
4. **Full-refresh ELT** - incremental loading is documented but not enabled (volume does not require it).
5. **Surrogate keys** - non-SCD dimensions use `ROW_NUMBER()`, so a membership change needs a refresh.
6. **Approximations** - time-weighted minutes from discrete readings; monthly logistics allocated per day.
7. **No production authentication** - the role model is a demonstration, not identity management.
8. **Kafka on Windows** is not officially supported by Apache.

## 15.2 Analytical limitations

1. The commercial data is synthetic; no real Savanna Fresh figures exist.
2. The causal attribution factor is modelled, not measured; the production DiD design is documented but not executed.
3. The fairness analysis compares rooms and branches, not people.
4. MTTA has no real observations yet - only the test fixture.
5. The four-fifths disparity (0.70 / 0.44) is reported but not remediated, because remediation would change an approved business rule.

## 15.3 Academic unknowns

The lecturer's original CAT 2 brief, deadline, rubric, weighting, defence schedule and AI-assistance policy are unknown. Power BI, individual-vs-group submission and the acceptability of the four-room/8°C configuration remain open questions.

## 15.4 Deferred work

- T-207 Power BI report (DEC-02).
- T-302 to T-304 predictive analytics (DEC-04).

## 15.5 Future work

1. Measure the real spoilage baseline and MTTA in a pilot, then re-run the ROI model.
2. Per-room alert thresholds if the lecturer/owner approves (would address the fairness finding).
3. Production identity and access management.
4. Power BI or another served BI layer over the metric views.
5. Incremental ELT if event volume grows.
6. Real sensors over MQTT with TLS.
