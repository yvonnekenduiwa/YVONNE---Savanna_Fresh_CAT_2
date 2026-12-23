# Three-Minute Demo Video - Script and Recording Plan

**Requirement:** F-04 (CAT 2 brief §2; Week 12 notes).
**Status:** script ready - **recording is an owner action** (screen recording cannot be produced by the implementation agent).

## 1. Recording setup

1. Start the system: `scripts\start_system.ps1` (broker → topics → DB → consumer → producer → dashboard).
2. Open the dashboard at `http://localhost:8501`, browser zoom 100%, desktop 1366×768 for the main shots and one mobile-width shot (375×667) for the responsive segment.
3. Have `docs/capstone/CAPSTONE_REPORT.pdf` open for the closing shot.
4. Record with any screen recorder (Windows Game Bar `Win+G`, OBS or PowerPoint recording). Target 2:50 to leave margin.

## 2. Storyboard

| Time | Screen | Narration |
|---|---|---|
| 0:00-0:15 | Title card: "Savanna Fresh Cold-Chain Intelligence - BIT 2401 CAT 2" + name/registration | "This is Savanna Fresh's cold-chain BI system: real-time monitoring, a governed analytical layer and a business case." |
| 0:15-0:35 | Overview page, live readings | "Six sensors across four cold rooms stream through Kafka; the dashboard shows the live state and a DATA AS OF stamp." |
| 0:35-0:55 | Trigger a breach (producer storyline) → Alerts page | "A sustained breach is detected in event time, an incident is confirmed after five minutes, and one SMS is sent." |
| 0:55-1:15 | Incident log + Acknowledge control | "Operators acknowledge the alert - that acknowledgement is what makes MTTA measurable." |
| 1:15-1:45 | Business KPIs page: North Star, compliance chart, Gross Profit bridge | "Business metrics come from the semantic layer: Safe Stock-Hours, compliance by room, and both Gross Profit definitions with the bridge between them." |
| 1:45-2:05 | Role switch to Operations analyst | "Access is role-based: the analyst sees operational data, is branch-scoped, and cannot see commercial metrics - the restriction is shown, not hidden." |
| 2:05-2:25 | Architecture diagram (target architecture) | "Bronze, Silver and Gold sit beside the untouched operational system; the semantic layer serves both Streamlit and any future BI tool." |
| 2:25-2:45 | Business case page (NPV range) | "The ROI model reproduces the course example and reports an honest range for Savanna Fresh - including a negative base case at the synthetic spoilage baseline." |
| 2:45-2:55 | Governance annex + charter | "Governance is mandatory: DPA mapping, fairness assessment, Ethics Charter with named owners." |
| 2:55-3:00 | Closing card | "All data is simulated or synthetic. Thank you." |

## 3. Rules

- Do not show the `.env`, API keys or phone numbers (they are masked anyway).
- Do not claim production deployment or real business results.
- Show the actual system; no mocked screens.
- Keep the honest simulation statement in the narration.

## 4. Fallback

If the live system fails on the recording day, record from the dashboard running on the existing database and show the measured latency/recovery reports as static slides - never fake a live interaction.
