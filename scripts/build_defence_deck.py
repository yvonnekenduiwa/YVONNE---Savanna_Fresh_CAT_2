"""Generate the CAT 2 defence deck (10-minute anatomy, Week 12 notes).

Usage: python scripts/build_defence_deck.py
Output: docs/capstone/Savanna_Fresh_CAT2_Defence.pptx
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "capstone" / "Savanna_Fresh_CAT2_Defence.pptx"

GREEN = RGBColor(0x14, 0x53, 0x2D)
DARK = RGBColor(0x1F, 0x29, 0x37)
GREY = RGBColor(0x6B, 0x72, 0x80)
LIGHT = RGBColor(0xF0, 0xFD, 0xF4)

# (title, [(text, level)], notes)
SLIDES = [
    ("Savanna Fresh Cold-Chain Intelligence",
     [("BIT 2401 Advanced Business Intelligence - CAT 2 Capstone", 0),
      ("Kenduiwa Cheruto Yvonne · SCT221-D1-0064/2023", 0),
      ("JKUAT · 2026-12-21", 0)],
     "0:00-0:10. Greet the panel, state the project in one sentence: a working real-time cold-chain BI system "
     "extended into a governed analytical platform."),

    ("The answer first",
     [("A working real-time BI system, extended into a governed analytical layer - not a slide deck", 0),
      ("38 warehouse models · 16 certified metrics · mandatory governance annex · reproducible ROI", 0),
      ("The business case is honest and conditional: the base case is negative at the synthetic spoilage baseline", 0)],
     "0:10-0:20. Pyramid principle: lead with the recommendation. Say clearly that the ROI is not oversold."),

    ("Problem and cost of the status quo",
     [("Disconnected data - POS, e-commerce and supplier records in different systems", 0),
      ("Inconsistent Gross Profit - Sales say Revenue - COGS; Finance includes logistics and spoilage", 0),
      ("Delayed spoilage detection - cold-room excursions found after stock is lost", 0),
      ("Cost: decisions on untrusted numbers, and perishable loss that is not visible in time", 0)],
     "0:20-1:10. The three problems from the brief. Emphasise the metric-trust problem: two teams, two numbers."),

    ("Where we started: BI maturity 2.2 / 5",
     [("Data integration 3 · Metric consistency 1 · Timeliness 4 · Governance 2 · Data culture 1", 0),
      ("Strong streaming engineering, almost no metric or governance layer", 0),
      ("Target 3.8 - the gap is semantics, governance and culture, not more streaming", 0)],
     "1:10-2:00. Explain that the maturity audit drives the scope: the advanced element already exists, "
     "so the capstone had to build what was missing."),

    ("Architecture: preserving the stream, adding the analytical plane",
     [("As-is: IoT → Kafka → processor → SQLite → Streamlit (verified)", 0),
      ("To-be: the same operational path, plus a separate analytics plane", 0),
      ("Bronze raw → Silver conformed → Gold star schema → semantic layer → Streamlit / future Power BI", 0),
      ("Read-only snapshot extraction; the operational database is never modified", 0)],
     "2:00-2:40. Show the diagram. Stress that nothing working was replaced - the analytics plane is additive."),

    ("The analytical foundation",
     [("38 SQL models: 13 Bronze, 9 Silver, 16 Gold", 0),
      ("Star schema with SCD2 on storage room, sensor and supplier - the Supplier dimension named in the Assignment 1 brief", 0),
      ("Point-in-time fact joins; the rule in force is recorded in dim_rule", 0),
      ("Data quality: 41/41 rules passed · Reconciliation: 23 passed, 0 failed, 1 advisory warning", 0),
      ("Idempotent: two builds produce identical content", 0)],
     "2:40-3:20. Mention the advisory warning honestly: broker offsets include historical replays."),

    ("Advanced element: real-time, verified fresh",
     [("Real-time is one of the three accepted advanced options", 0),
      ("Fresh latency run: n = 180, p50 1,448 ms, p95 1,487 ms", 0),
      ("Consumer killed and restarted: 60/60 events, lag 30 → 0, 0 duplicates, replay 60", 0),
      ("Event-time windows, watermarks, late-event policy, at-least-once delivery with replay-safe idempotent writes", 0)],
     "3:20-4:40. This is the live-demo moment: show the dashboard, trigger a breach storyline, show the incident "
     "and the acknowledgement. If the demo fails, use the recorded fallback."),

    ("Semantic layer and the Gross Profit crisis",
     [("19 metrics defined in YAML: 16 certified, 3 planned with reasons", 0),
      ("16 SQL views compiled - the same definitions serve Streamlit and any BI tool", 0),
      ("Gross Profit - Commercial = Revenue - COGS", 0),
      ("Gross Profit - Finance = Revenue - COGS - Logistics - Spoilage", 0),
      ("The bridge between them is tested - the disagreement becomes measurable, not political", 0)],
     "4:40-5:20. Emphasise decoupling business logic from the BI tool (course concept)."),

    ("Governance and ethics annex (mandatory)",
     [("Classification of every asset · role-based access · branch row-level scope · phone masking · audit log", 0),
      ("Kenya DPA 2019 mapping with a 72-hour breach runbook and privacy notice", 0),
      ("Fairness measured: burden ratio 1.37 by room (Dairy above 1.25x median), 1.09 by branch - reported, not hidden", 0),
      ("Data Ethics Charter with named owners and an annual review date", 0),
      ("Implemented vs proposed is stated explicitly - no invented controls", 0)],
     "5:20-6:20. One minute per the anatomy. The fairness disparity is the most defensible thing to say: we found it and reported it."),

    ("Business value: North Star and scorecard",
     [("North Star: Safe Stock-Hours % - capacity-weighted time in target range = 82.2% today", 0),
      ("Balanced scorecard across financial, customer, process and learning perspectives", 0),
      ("Three OKRs with measurable key results", 0),
      ("Leading indicators: compliance, excursions, MTTA, detection latency", 0)],
     "6:20-6:50. Explain why not a vanity metric."),

    ("ROI: honest, reproducible, conditional",
     [("Formulas reproduce the Week 12 course example exactly (60% ROI, 6.46 months)", 0),
      ("Course example kept separate - it is not Savanna Fresh evidence", 0),
      ("Base case at the synthetic 0.43% spoilage baseline: NPV -KES 204,276, P(NPV>0) = 0%", 0),
      ("Break-even spoilage baseline: 1.61%", 0),
      ("With labour savings: NPV +KES 124,660, payback 22.5 months", 0),
      ("Recommendation: measure the real baseline in a pilot before a commercial commitment", 0)],
     "6:50-8:50. Spend time here - the ROI is worth 3 minutes. Explain why the base case is negative and why that is "
     "a finding, not a failure: the system's economics depend on a spoilage baseline nobody has measured."),

    ("Change management: ADKAR",
     [("Awareness - cost-of-status-quo briefing", 0),
      ("Desire - branch champions tied to their targets", 0),
      ("Knowledge - KPI dictionary and training", 0),
      ("Ability - acknowledge-in-workflow, parallel run", 0),
      ("Reinforcement - adoption telemetry, quarterly review", 0),
      ("Resistance archetypes answered: 'Excel is faster', 'I don't trust it', 'It threatens my judgement'", 0)],
     "8:50-9:25. Keep it short: adoption is the difference between a dashboard and a transformation."),

    ("Ask and roadmap",
     [("For the owner/lecturer: confirm Power BI, submission format, prototype specification, AI policy", 0),
      ("Next technical steps: measure the real spoilage baseline; per-room thresholds if approved", 0),
      ("Production steps: identity management, ODPC registration, processor agreement", 0),
      ("The ask: approve the direction and support the baseline measurement", 0)],
     "9:25-9:55. One minute. Be specific about what is needed."),

    ("Honest close",
     [("Simulated sensor data and synthetic commercial data - labelled everywhere", 0),
      ("Deferred by decision: Power BI (DEC-02), predictive analytics (DEC-04)", 0),
      ("116 automated tests pass; every number in the report is reproducible", 0),
      ("Thank you - questions welcome", 0)],
     "9:55-10:00. Close cleanly. Do not overrun."),
]

QA_SLIDES = [
    ("Backup: likely questions",
     [("Why is the ROI negative? - Because the synthetic spoilage baseline is 0.43%; the break-even is 1.61% and the real figure is unknown.", 0),
      ("Why no Power BI? - Deferred by DEC-02 pending lecturer confirmation; Streamlit is the verified primary interface.", 0),
      ("Why four rooms and 8°C? - The existing verified rule from the Week 9 lab; the CAT 2 prototype paragraph describes a different prototype and calls the threshold illustrative.", 0),
      ("Is this just Assignment 2 again? - No: 38 new analytical models, 16 metrics, a governance annex and an ROI model were added; the streaming system was preserved and re-verified.", 0),
      ("Where is the causal proof? - Not claimed: the DiD design is documented; only intermediate outcomes are measured.", 0),
      ("What is the biggest weakness? - No real business data and no production identity management.", 0)],
     "Backup slide - use only if asked. Full Q&A bank in docs/capstone/DEFENCE_QA_BANK.md."),
]


def add_textbox(slide, left, top, width, height):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    return frame


def style_run(run, size, color=DARK, bold=False):
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.name = "Segoe UI"


def add_title(slide, text):
    frame = add_textbox(slide, 0.6, 0.4, 12.1, 1.1)
    paragraph = frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = text
    style_run(run, 30, GREEN, bold=True)


def add_bullets(slide, items):
    frame = add_textbox(slide, 0.7, 1.7, 12.0, 4.9)
    first = True
    for text, level in items:
        paragraph = frame.paragraphs[0] if first else frame.add_paragraph()
        first = False
        run = paragraph.add_run()
        run.text = ("• " if level == 0 else "– ") + text
        style_run(run, 20 if level == 0 else 16, DARK if level == 0 else GREY)
        paragraph.space_after = Pt(8)


def add_footer(slide, number, total):
    frame = add_textbox(slide, 0.6, 7.0, 12.1, 0.35)
    run = frame.paragraphs[0].add_run()
    run.text = f"Kenduiwa Cheruto Yvonne · SCT221-D1-0064/2023 · BIT 2401 CAT 2 · {number}/{total}"
    style_run(run, 10, GREY)


def main() -> int:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    slides = SLIDES + QA_SLIDES
    for index, (title, items, notes) in enumerate(slides, 1):
        slide = prs.slides.add_slide(blank)
        if index == 1:
            frame = add_textbox(slide, 0.8, 2.2, 11.7, 2.2)
            run = frame.paragraphs[0].add_run()
            run.text = title
            style_run(run, 40, GREEN, bold=True)
            sub = frame.add_paragraph()
            run = sub.add_run()
            run.text = "An end-to-end BI transformation with a governed semantic layer and a defensible business case"
            style_run(run, 20, DARK)
            frame2 = add_textbox(slide, 0.8, 4.6, 11.7, 1.6)
            for i, (text, _) in enumerate(items):
                p = frame2.paragraphs[0] if i == 0 else frame2.add_paragraph()
                r = p.add_run()
                r.text = text
                style_run(r, 16, GREY)
        else:
            add_title(slide, title)
            add_bullets(slide, items)
        add_footer(slide, index, len(slides))
        slide.notes_slide.notes_text_frame.text = notes
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(f"defence deck written: {OUT} ({len(slides)} slides)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
