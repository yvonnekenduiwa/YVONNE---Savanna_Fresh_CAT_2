"""Assemble the consolidated capstone report: Markdown -> HTML -> (optionally) PDF.

The report is built from the independently verified chapter documents so
there is exactly one source for every section and no duplicated content.

Usage:
    python scripts/build_capstone_report.py
    python scripts/build_capstone_report.py --pdf
"""
from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

COVER = """# Savanna Fresh Cold-Chain Intelligence

## An End-to-End BI Transformation with Real-Time Analytics, a Governed Semantic Layer and a Defensible Business Case

**Course:** Advanced Business Intelligence (BIT 2401) - JKUAT
**Student:** Kenduiwa Cheruto Yvonne
**Registration:** SCT221-D1-0064/2023
**Date:** 2026-12-21
**Version:** 1.0
**Project:** `Savanna_Fresh_CAT_2`

<div class="pagebreak"></div>
"""

CHAPTERS = [
    ("", "docs/capstone/report/01_executive_summary.md"),
    ("1.", "docs/capstone/report/02_introduction.md"),
    ("2.", "docs/capstone/MATURITY_AUDIT.md"),
    ("3.", "docs/capstone/TARGET_ARCHITECTURE.md"),
    ("4.", "docs/analytics/DATA_MODEL.md"),
    ("5.", "docs/analytics/METRIC_CATALOGUE.md"),
    ("6.", "docs/capstone/ADVANCED_BI.md"),
    ("7.", "docs/capstone/GOVERNANCE_ETHICS_ANNEX.md"),
    ("8.", "docs/capstone/governance/DPA_MAPPING.md"),
    ("9.", "docs/capstone/governance/FAIRNESS_ASSESSMENT.md"),
    ("10.", "docs/capstone/governance/DATA_ETHICS_CHARTER.md"),
    ("11.", "docs/capstone/BUSINESS_VALUE.md"),
    ("12.", "docs/capstone/BUSINESS_CASE.md"),
    ("13.", "docs/capstone/ADKAR_PLAN.md"),
    ("14.", "docs/capstone/report/03_results.md"),
    ("15.", "docs/capstone/report/04_limitations.md"),
    ("16.", "docs/capstone/report/05_conclusion.md"),
    ("17.", "docs/capstone/report/08_references.md"),
    ("Appendix A.", "docs/capstone/KPI_DICTIONARY.md"),
    ("Appendix B.", "docs/capstone/report/06_traceability.md"),
    ("Appendix C.", "evidence/cat2/EVIDENCE_REGISTER.md"),
    ("Appendix D.", "docs/capstone/report/07_reproduction.md"),
]

CSS = """
@page { size: A4; margin: 2cm 1.8cm; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; line-height: 1.4; color: #1a1a1a; }
h1 { font-size: 18pt; color: #14532d; border-bottom: 2px solid #14532d; padding-bottom: 4px; margin-top: 18pt; }
h2 { font-size: 14pt; color: #166534; margin-top: 14pt; }
h3 { font-size: 12pt; color: #1f2937; margin-top: 12pt; }
h4 { font-size: 11pt; color: #374151; }
table { border-collapse: collapse; width: 100%; margin: 8pt 0; font-size: 9pt; }
th { background: #f0fdf4; border: 1px solid #9ca3af; padding: 4px 6px; text-align: left; }
td { border: 1px solid #d1d5db; padding: 4px 6px; vertical-align: top; }
code { font-family: Consolas, monospace; font-size: 8.5pt; background: #f3f4f6; padding: 1px 3px; }
pre { font-family: Consolas, monospace; font-size: 8.5pt; background: #f9fafb; border: 1px solid #e5e7eb; padding: 6px; white-space: pre-wrap; }
blockquote { border-left: 3px solid #9ca3af; margin-left: 0; padding-left: 10px; color: #4b5563; }
.pagebreak { page-break-after: always; }
"""


def transform(text: str, label: str) -> tuple[str, str]:
    """Demote headings, prefix the chapter number, and return (text, title)."""
    lines = text.split("\n")
    out: list[str] = []
    in_code = False
    title = ""
    title_done = False
    for line in lines:
        if line.lstrip().startswith("```"):
            in_code = not in_code
            out.append(line)
            continue
        match = None if in_code else re.match(r"^(#{1,5}) (.*)$", line)
        if match:
            hashes, heading = len(match.group(1)), match.group(2)
            if hashes == 1 and not title_done:
                if label and heading.startswith(label + " "):
                    heading = heading[len(label) + 1:]
                title = heading
                prefix = f"{label} " if label else ""
                out.append(f"# {prefix}{heading}")
                title_done = True
            else:
                # The chapter title occupies H1, so the source hierarchy stays as it is.
                out.append(line)
        else:
            out.append(line)
    return "\n".join(out), title


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true", help="also convert to PDF with Word")
    parser.add_argument("--docx", action="store_true", help="also build the editable Word document")
    args = parser.parse_args(argv)

    chapters = []
    toc = []
    for label, rel in CHAPTERS:
        text = (ROOT / rel).read_text(encoding="utf-8")
        body, title = transform(text, label)
        chapters.append(body)
        chapter_title = next(line[2:] for line in body.split("\n") if line.startswith("# "))
        toc.append(f"- {chapter_title}")

    markdown_text = "\n\n".join([
        COVER,
        "# Contents\n\n" + "\n".join(toc),
        *chapters,
    ])
    md_path = ROOT / "docs" / "capstone" / "CAPSTONE_REPORT.md"
    md_path.write_text(markdown_text, encoding="utf-8")

    import markdown

    body_html = markdown.markdown(markdown_text, extensions=["tables", "fenced_code", "sane_lists"])
    html = (
        '<!DOCTYPE html><html><head><meta charset="utf-8">'
        f"<style>{CSS}</style></head><body>{body_html}</body></html>"
    )
    html_path = ROOT / "docs" / "capstone" / "CAPSTONE_REPORT.html"
    html_path.write_text(html, encoding="utf-8")
    print(f"markdown: {md_path}")
    print(f"html:     {html_path}")

    if args.docx:
        from md_to_docx import markdown_to_docx

        docx_path = ROOT / "docs" / "capstone" / "CAPSTONE_REPORT.docx"
        markdown_to_docx(markdown_text, docx_path, chapters=chapters)
        print(f"docx:     {docx_path}")

    if args.pdf:
        pdf_path = ROOT / "docs" / "capstone" / "CAPSTONE_REPORT.pdf"
        script = ROOT / "scripts" / "html_to_pdf.ps1"
        subprocess.run(
            ["powershell", "-ExecutionPolicy", "Bypass", "-File", str(script),
             "-Html", str(html_path), "-Pdf", str(pdf_path)],
            check=True,
        )
        print(f"pdf:      {pdf_path} ({pdf_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
