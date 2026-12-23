# Architecture Decision Record - Savanna Fresh CAT 2

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Created:** 2026-12-21 (Stage 004, authorised implementation)
**Authority:** the owner's Stage 004 authorisation message, which approved Report 003 v1.1 and DEC-01 to DEC-11 "subject to the qualifications below".
**Companion records:** `BIT_2401_CAT_2\003_IMPLEMENTATION_PLANNING\003_CAT_2_MASTER_IMPLEMENTATION_PLAN_v1.1.md` and `IMPLEMENTATION_PROGRESS_TRACKER.md`.

Status values: **APPROVED** · **OPEN** (needs lecturer or owner input) · **DEFERRED** (not done now).

## 1. Owner decisions (DEC series)

| ADR | Maps to | Decision | Status |
|---|---|---|---|
| ADR-001 | DEC-01 | Retain four storage rooms, 8°C threshold and 300-second alert duration. Do not redesign the streaming system to match the illustrative prototype description. Lecturer confirmation recorded as outstanding. | **APPROVED** (confirmation open) |
| ADR-002 | DEC-02 | Streamlit remains the primary BI interface; T-207 (Power BI) is deferred until the lecturer confirms it is compulsory. No new tool installed while unresolved. | **DEFERRED** |
| ADR-003 | DEC-03 | Proceed on the individual-submission basis indicated by the CAT 2 brief. Keep the group filename reference as an unresolved documentation issue; no group members are invented. | **APPROVED** (filename open) |
| ADR-004 | DEC-04 | The existing real-time streaming implementation is the mandatory advanced BI element. T-302, T-303 and T-304 are deferred; T-301 and T-305 are completed. | **APPROVED** |
| ADR-005 | DEC-05 | Use in-project SQL models plus YAML metric definitions. No external semantic-layer platform. | **APPROVED** |
| ADR-006 | DEC-06 | Keep the Week 12 course example separate from the capstone ROI model. Label all synthetic and assumed values. | **APPROVED** |
| ADR-007 | DEC-07 | Initialise Git, establish the baseline commit and tag, prepare for publication. No publication until the secret scan and repository-content review pass. | **APPROVED** |
| ADR-008 | DEC-08 | Follow the lecturer's actual AI-assistance policy. | **OPEN** - policy not yet verified |
| ADR-009 | DEC-09 | Implement the minimum demonstrable role-based access model from the plan. | **APPROVED** |
| ADR-010 | DEC-10 | Seek a genuine classmate review; if unavailable, document the limitation. Never fabricate reviewer identities or feedback. | **APPROVED** |
| ADR-011 | DEC-11 | Reuse verified Assignment 2 documentation, extend and correct it. | **APPROVED** |

## 2. Implementation decisions (architecture and tooling)

| ADR | Decision | Rationale |
|---|---|---|
| ADR-012 | Analytical warehouse = a separate SQLite database `data\analytics.db`; the operational `coldchain.db` is read-only through a temporary snapshot. | Keeps operational behaviour untouched and makes the analytics layer fully rebuildable. |
| ADR-013 | ELT runner = in-project Python CLI `python -m app.analytics.build` with a `ref()`-based dependency DAG. | Per DEC-05; no dbt/Cube.js dependency, works offline with the existing stack. |
| ADR-014 | Metric definitions = YAML catalogue compiled to SQL views plus a Python metrics API. | Declarative, testable, decoupled from any BI tool. |
| ADR-015 | BI presentation = the existing Streamlit console (primary); Power BI only if ADR-002 changes. | Preserves the verified interface. |
| ADR-016 | The AI build-session export `1sav\savanna-fresh-iot-pipeline.json` is excluded from the repository until ADR-008 is resolved. | Large file; publication depends on the AI-assistance policy. |
| ADR-017 | Baseline commits use the machine's existing global Git identity. | The owner's own Git identity is not known; no email was invented. **Review before publication.** |

## 3. Consequences

- No new runtime technology is introduced beyond PyYAML (needed by ADR-014 and installed from the existing uv tooling).
- The operational system, its thresholds and its dashboard are unchanged.
- Power BI and predictive analytics can be added later without rework because Gold marts and the semantic layer are tool-neutral.
- Publication of the repository remains blocked until ADR-007's checks pass and ADR-008 is resolved.
