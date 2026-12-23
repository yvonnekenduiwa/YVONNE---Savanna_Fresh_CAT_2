# Corporate Data Ethics Charter - Savanna Fresh Cold-Chain BI

**Version:** 1.0 · **Effective:** 2026-12-21 · **Next review:** 2027-12-21
**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023 (Data & BI Owner)

## Preamble

This charter governs the collection, storage, analysis and use of data in the Savanna Fresh cold-chain Business Intelligence system. It exists so that the system's technical capability is matched by accountable, lawful and fair use. It applies to the operational stream, the analytical warehouse, the semantic layer, dashboards and any derived report.

## Article 1 - Purpose and lawful basis

Every dataset has a stated purpose and a recorded basis:

| Data | Purpose | Basis |
|---|---|---|
| Cold-chain temperature events (simulated) | Detect breaches and protect stock | Operational necessity - no personal data |
| SMS recipient number | Deliver breach alerts | Operator consent / legitimate interest, documented in the privacy notice |
| Audit-log actor | Accountability and security | Legitimate interest in system security |
| Synthetic commercial data | Analytics education and ROI modelling | Not personal data; clearly labelled synthetic |

No personal data is reused for a purpose other than the one recorded here.

## Article 2 - Classification and access

Data is classified Public / Internal / Confidential / Personal / Sensitive. Access follows least privilege through defined roles (executive viewer, operations analyst, data steward, administrator). Personal data is masked (never shown in full), branch-scoped roles are restricted to their branch, and small cells (n < 5) are suppressed. Credentials are never displayed or logged.

## Article 3 - Fairness commitments

We commit to measuring - not asserting - fairness:

- Group-level alert rates are computed for rooms and branches.
- The four-fifths heuristic is used as a screening tool (it is a heuristic, not a legal standard).
- Disparities trigger investigation of target-range and threshold design, with findings published even when unfavourable.
- If a predictive model is ever added, it must have a model card, group metrics and a documented human-review path.
- **Audit cadence:** fairness analysis at every major release and at least quarterly in operation.

## Article 4 - Human oversight

Automated alerts are **advisory**. They notify; they do not deny credit, employment or any other right. A human operator decides and acts on each alert. Any future automated decision affecting a person requires a documented human-review path (DPA s.35) before it is enabled.

## Article 5 - Transparency

- Every metric has a definition, formula, owner and lineage (`docs/capstone/KPI_DICTIONARY.md`).
- The definitions are machine-readable and version-controlled.
- Limitations and assumptions are documented next to results, not hidden in appendices.
- Synthetic data is labelled as synthetic in every table and report.

## Article 6 - Privacy and data-subject rights

Data is minimised, masked, aggregated and suppressed before display. Individuals may request access, correction, deletion or objection; requests are honoured within the documented procedure. Retention is limited and deletion propagates to derived tables by rebuild.

## Article 7 - Security and breach response

Secrets live only in the environment, excluded from version control. A breach is contained, assessed and - where a real risk exists - notified within 72 hours. The procedure is in `DPA_MAPPING.md` §6.

## Article 8 - Accountability and ownership

| Role | Named owner | Responsibility |
|---|---|---|
| Data & BI Owner (accountable) | Kenduiwa Cheruto Yvonne | Final decisions |
| Data Steward | Kenduiwa Cheruto Yvonne | Classification, quality, dictionary |
| Privacy & Security Lead | Kenduiwa Cheruto Yvonne (lecturer oversight) | DPA, access review, incidents |
| Ethics Reviewer | Lecturer / peer reviewer | Charter review, fairness sign-off |
| Independent Verifier | Peer reviewer / re-run of tests | Confirms claims |

A charter without owners is a PDF, not a control. Every commitment above has an owner and the annual review date at the top of this document.

## Article 9 - Amendment

Changes are versioned in Git, reviewed by the Ethics Reviewer and announced to users. Version 1.0 was authored on 2026-12-21 as part of the BIT 2401 CAT 2 capstone.
