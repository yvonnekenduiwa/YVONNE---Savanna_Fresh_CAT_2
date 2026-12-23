# Project Closure - CAT 2 Implementation

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Task:** T-608
**Date:** 2026-12-21
**Status:** implementation and documentation closed; owner actions outstanding

## 1. What was delivered

- An analytical warehouse (38 SQL models) with a star schema, SCD2 dimensions and point-in-time joins.
- A governed semantic layer (19 metrics: 16 certified, 3 planned) with a generated KPI dictionary.
- Working governance controls: RBAC, branch RLS, masking, suppression, audit logging; DPA mapping, fairness assessment and Ethics Charter.
- A reproducible ROI model (TCO, sensitivity, Monte Carlo), a business case and an ADKAR plan.
- A consolidated 59-page capstone report and a 15-slide defence deck.

## 2. Final task state (54 tasks)

| State | Count | Tasks |
|---|---:|---|
| COMPLETE | 46 | All except the rows below |
| DEFERRED (approved decisions) | 4 | T-207 (DEC-02), T-302, T-303, T-304 (DEC-04) |
| BLOCKED (owner actions) | 4 | T-602 (publication), T-603 (video), T-605 (peer review), T-607 (rehearsal/delivery) |

## 3. Checkpoints

| Checkpoint | State |
|---|---|
| CP-00 Plan approval | COMPLETE |
| CP-01 Scope and baseline | COMPLETE |
| CP-02 Analytical foundation | COMPLETE |
| CP-03 Semantic layer | COMPLETE |
| CP-04 Advanced BI | COMPLETE |
| CP-05 Governance and ethics | COMPLETE |
| CP-06 Business value | COMPLETE |
| CP-07 Submission package | BLOCKED (owner actions) |
| CP-08 Defence | BLOCKED (delivery pending owner) |

## 4. Final verified results

| Measure | Result |
|---|---|
| Automated tests | 116 passed |
| Warehouse models | 38 |
| DQ rules | 41/41 passed |
| Reconciliation | 23 passed, 0 failed, 1 advisory |
| Latency (fresh) | p50 1,448 ms / p95 1,487 ms |
| Recovery (fresh) | PASSED - 60/60, lag 30 → 0, 0 duplicates |
| Certified metrics | 16 |
| North Star | 82.2% |
| Secret scan | CLEAN |

## 5. Lessons learned

1. Long-running verification must not be piped through PowerShell when its exit code matters.
2. Derived views must be dropped before a full warehouse refresh.
3. Ratio metrics must be re-aggregated from source rows.
4. A negative ROI honestly reported is stronger than a tuned positive one.
5. Cost allocation errors (branch-day costs multiplied by product rows) are easy to miss without a bridge identity test.

## 6. Outstanding owner actions

1. Confirm Power BI, submission format, prototype specification, deadline, rubric and AI policy with the lecturer.
2. Review repository contents and publish (DEC-07).
3. Record the 3-minute demo video.
4. Obtain the peer review.
5. Confirm the final report filename.
6. Rehearse and deliver the defence.
7. Submit the final package to the lecturer.

## 7. Archive

All evidence is under `evidence/cat2/` in the development copy, checkpoint reports under `BIT_2401_CAT_2/004_IMPLEMENTATION/`, and the tracker at `BIT_2401_CAT_2/003_IMPLEMENTATION_PLANNING/IMPLEMENTATION_PROGRESS_TRACKER.md`.

The original Assignment 2 directory remains untouched (15,967 files).
