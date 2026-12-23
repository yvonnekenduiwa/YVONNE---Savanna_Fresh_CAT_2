# Defence Q&A Bank and Rehearsal Plan

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Task:** T-607 (preparation complete; rehearsal and delivery are owner actions)
**Deck:** `docs/capstone/Savanna_Fresh_CAT2_Defence.pptx` (15 slides, 10-minute anatomy + backup)

## 1. Likely questions and defensible answers

| # | Question | Answer |
|---|---|---|
| 1 | Why is the ROI negative? | Because the only available spoilage baseline is synthetic (0.43%) and the model is conservative. The break-even baseline is 1.61%, and with labour savings NPV is +KES 124,660. I report the range rather than tune assumptions to force a positive number. |
| 2 | Isn't this just Assignment 2 again? | No. Assignment 2 is the streaming system. This adds 38 analytical models, a star schema with SCD2, 16 certified metrics, a governance annex and an ROI model. The streaming system was preserved and re-verified, not rebuilt. |
| 3 | Why no Power BI? | DEC-02: deferred pending lecturer confirmation. The semantic layer is tool-neutral and exposes SQL views, so Power BI can be added without rework. Streamlit is the verified interface. |
| 4 | Why four rooms and 8°C for 5 minutes? | That is the verified Week 9 lab rule. The CAT 2 summary describes a different prototype (it even says broker and notifications were not implemented) and calls the threshold illustrative. It is documented as an open question, not silently changed. |
| 5 | Where is the predictive analytics? | Deferred by DEC-04. Real-time is one of the three accepted advanced elements and is fully evidenced. I did not add a model to look advanced. |
| 6 | How do you know the analytics did not corrupt the operational database? | The source is opened read-only, read from a consistent snapshot, and fingerprinted (SHA-256) before and after every build; a test proves writes are rejected. |
| 7 | Is the semantic layer real without dbt or Cube.js? | The course requires the concept: business logic decoupled from the BI tool. I implemented it with YAML definitions, a compiler to SQL views and a tested API. dbt is one tool, not the requirement. |
| 8 | What exactly is advanced? | Real-time event-time processing with watermarks, a breach state machine, near-real-time alerting and a live dashboard - measured at p50 1,448 ms and proven recoverable after a hard kill. |
| 9 | How did you validate the metric definitions? | Each certified metric is reconciled against an independent calculation of the same definition; the Gross Profit bridge identity is asserted as a separate test. |
| 10 | Is the fairness analysis meaningful for rooms? | It is an analogue, not a demographic audit. It found a genuine 0.70/0.44 disparity, which I reported. The likely cause is one global threshold against different room targets. |
| 11 | What is the biggest weakness? | No real business data and no production identity management. Both are stated in the report. |
| 12 | What would you do with six more months? | Measure the real spoilage baseline, run the DiD pilot, add per-room thresholds if approved, then scale. |
| 13 | How is Kenya DPA addressed? | An obligation-by-obligation mapping, a privacy notice, a 72-hour breach runbook, masking, suppression and deletion procedure - with production gaps stated. |
| 14 | Why is the spoilage data synthetic? | No Savanna Fresh data exists in the workspace; the capstone labels every synthetic figure instead of inventing real ones. |
| 15 | How do you know the tests are not trivial? | There are negative tests: a corrupted fixture must fail the DQ rules, a readonly connection must reject writes, a changed attribute must create a new SCD version. |
| 16 | Why SQLite? | It is already part of the verified stack, requires no new technology, and is adequate at demo scale. The limitations are documented. |
| 17 | What happens if the dashboard is down during the defence? | I have a recorded fallback and screenshot evidence. |

## 2. Rehearsal plan

1. **Rehearsal 1 (timing):** full run with the deck; record the duration per section (target 2 / 3 / 1 / 3 / 1 minutes).
2. **Rehearsal 2 (demo):** live system dry run - start the system, trigger the breach storyline, acknowledge, open the KPI page; time the demo segment.
3. **Rehearsal 3 (Q&A):** drill the questions above; answer each in under 60 seconds.
4. **Fallback check:** verify the recorded demo video plays before the defence.

## 3. Timing target

| Section | Budget |
|---|---|
| Problem and status quo | 2:00 |
| Architecture and demo | 3:00 |
| Governance annex | 1:00 |
| ROI and adoption | 3:00 |
| Ask and roadmap | 1:00 |
| **Total** | **10:00** |

## 4. Status

Preparation is complete (deck + Q&A bank + plan). The rehearsals and the actual defence are **owner actions** and have not been performed - the tracker records T-607 as BLOCKED for that reason.
