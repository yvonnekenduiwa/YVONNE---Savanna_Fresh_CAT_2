"""Convert the assembled capstone markdown chapters into a styled Word document.

Features: title page, TOC field (updated later by Word), heading styles,
numbered chapters from the source text, inline bold/italic/code, bullet and
numbered lists, pipe tables with captions, fenced code blocks, blockquotes,
figures with captions, footer with the student identity and page numbers.

Usage (normally called by build_capstone_report.py --docx):
    python scripts/md_to_docx.py --md docs/capstone/CAPSTONE_REPORT.md --out docs/capstone/report.docx
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
GREEN = RGBColor(0x14, 0x53, 0x2D)
DARK = RGBColor(0x1F, 0x29, 0x37)
GREY = RGBColor(0x6B, 0x72, 0x80)

IDENTITY = "Kenduiwa Cheruto Yvonne · SCT221-D1-0064/2023"
COURSE = "BIT 2401 Advanced Business Intelligence · JKUAT"
TITLE = "Savanna Fresh Cold-Chain Intelligence"
SUBTITLE = ("An End-to-End BI Transformation with Real-Time Analytics, a Governed Semantic Layer "
            "and a Defensible Business Case")

INLINE_RE = re.compile(r"(\*\*.+?\*\*|`[^`]+?`|\*[^*\s][^*]*?\*)")


# --------------------------------------------------------------------------- low level

def _shade(element, color: str) -> None:
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), color)
    element.append(shading)


def _field(paragraph, instruction: str, placeholder: str = "") -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = instruction
    separate = OxmlElement("w:fldChar"); separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t"); text.text = placeholder
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    run._r.append(begin); run._r.append(instr); run._r.append(separate); run._r.append(text); run._r.append(end)


def add_inline(paragraph, text: str) -> None:
    for part in INLINE_RE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            run = paragraph.add_run(part[2:-2]); run.bold = True
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            run = paragraph.add_run(part[1:-1]); run.font.name = "Consolas"; run.font.size = Pt(8.5)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            run = paragraph.add_run(part[1:-1]); run.italic = True
        else:
            paragraph.add_run(part)


def setup_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = DARK
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.08
    for level, size, color in ((1, 18, GREEN), (2, 14, GREEN), (3, 12, DARK), (4, 11, DARK)):
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Segoe UI"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = color
        style.paragraph_format.space_before = Pt(14 if level == 1 else 10)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True
    for name in ("List Bullet", "List Number", "List Bullet 2"):
        doc.styles[name].font.name = "Segoe UI"
        doc.styles[name].font.size = Pt(10.5)


def setup_page(doc: Document) -> None:
    section = doc.sections[0]
    section.page_height, section.page_width = Cm(29.7), Cm(21.0)
    section.left_margin = section.right_margin = Cm(2.2)
    section.top_margin = section.bottom_margin = Cm(2.0)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run(f"{IDENTITY}   ·   Page ")
    run.font.size = Pt(8.5); run.font.color.rgb = GREY
    _field(footer, "PAGE", "1")
    for r in footer.runs:
        r.font.size = Pt(8.5); r.font.color.rgb = GREY


def title_page(doc: Document) -> None:
    for _ in range(5):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("JKUAT · SCHOOL OF COMPUTING AND INFORMATION TECHNOLOGY")
    r.font.size = Pt(10); r.font.color.rgb = GREY; r.bold = True
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(TITLE); r.font.size = Pt(30); r.bold = True; r.font.color.rgb = GREEN
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(SUBTITLE); r.font.size = Pt(13); r.font.color.rgb = DARK
    for _ in range(4):
        doc.add_paragraph()
    for label, value in (("Course", COURSE),
                         ("Student", "Kenduiwa Cheruto Yvonne"),
                         ("Registration", "SCT221-D1-0064/2023"),
                         ("Project", "Savanna Fresh Cold-Chain Monitoring - CAT 2 Capstone"),
                         ("Date", "2026-12-21"),
                         ("Version", "1.0 (final documentation)")):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(f"{label}: {value}"); r.font.size = Pt(11)
        r.font.color.rgb = DARK
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("All sensor and commercial data in this report is simulated or synthetic.")
    r.font.size = Pt(9); r.italic = True; r.font.color.rgb = GREY
    doc.add_page_break()


def contents_page(doc: Document) -> None:
    p = doc.add_paragraph()
    r = p.add_run("Table of Contents")
    r.bold = True; r.font.size = Pt(18); r.font.color.rgb = GREEN
    p = doc.add_paragraph()
    _field(p, 'TOC \\o "1-3" \\h \\z \\u', "Update this field in Word to build the table of contents.")
    doc.add_page_break()


# --------------------------------------------------------------------------- block parsing

def _caption_for_table(last_paragraph: str, section_title: str) -> str:
    text = re.sub(r"[*`]", "", last_paragraph).strip().rstrip(":")
    if not text or len(text) > 110:
        text = section_title
    return text


def convert_chapter(doc: Document, markdown_text: str, counters: dict) -> None:
    lines = markdown_text.split("\n")
    i = 0
    in_code = False
    code_lines: list[str] = []
    table_lines: list[str] = []
    last_paragraph = ""
    section_title = ""

    def flush_table() -> None:
        nonlocal table_lines, last_paragraph
        rows = [line.strip().strip("|") for line in table_lines]
        table_lines = []
        if len(rows) < 2:
            return
        header = [c.strip() for c in rows[0].split("|")]
        body = []
        for row in rows[2:]:
            cells = [c.strip() for c in row.split("|")]
            if len(cells) < len(header):
                cells += [""] * (len(header) - len(cells))
            body.append(cells[:len(header)])
        counters["table"] += 1
        cap = doc.add_paragraph()
        cr = cap.add_run(f"Table {counters['table']}: {_caption_for_table(last_paragraph, section_title)}")
        cr.italic = True; cr.font.size = Pt(8.5); cr.font.color.rgb = GREY
        cap.paragraph_format.keep_with_next = True
        table = doc.add_table(rows=1, cols=len(header))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        hdr = table.rows[0].cells
        for j, text in enumerate(header):
            hdr[j].text = ""
            add_inline(hdr[j].paragraphs[0], text)
            for run in hdr[j].paragraphs[0].runs:
                run.bold = True; run.font.size = Pt(8.5)
            _shade(hdr[j]._tc.get_or_add_tcPr(), "F0FDF4")
        for row in body:
            cells = table.add_row().cells
            for j, text in enumerate(row):
                cells[j].text = ""
                add_inline(cells[j].paragraphs[0], text)
                for run in cells[j].paragraphs[0].runs:
                    run.font.size = Pt(8.5)
        doc.add_paragraph()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            if in_code:
                para = doc.add_paragraph()
                para.paragraph_format.space_after = Pt(2)
                run = para.add_run("\n".join(code_lines))
                run.font.name = "Consolas"; run.font.size = Pt(8.5)
                _shade(para._p.get_or_add_pPr(), "F9FAFB")
                code_lines = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code_lines.append(line)
            i += 1
            continue

        if stripped.startswith("|"):
            table_lines.append(line)
            i += 1
            continue
        if table_lines:
            flush_table()

        if not stripped:
            i += 1
            continue

        match = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if match:
            level, text = len(match.group(1)), match.group(2).strip()
            if level == 1:
                section_title = text
            doc.add_heading(text, level=min(level, 4))
            last_paragraph = text
            i += 1
            continue

        image = re.match(r"^!\[(.*?)\]\((.*?)\)$", stripped)
        if image:
            alt, rel = image.group(1), image.group(2)
            path = (ROOT / rel) if not Path(rel).is_absolute() else Path(rel)
            if path.exists():
                counters["figure"] += 1
                pic = doc.add_paragraph(); pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
                pic.add_run().add_picture(str(path), width=Inches(6.2))
                cap = doc.add_paragraph(); cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cr = cap.add_run(f"Figure {counters['figure']}: {alt}")
                cr.italic = True; cr.font.size = Pt(8.5); cr.font.color.rgb = GREY
            else:
                doc.add_paragraph(f"[missing figure: {rel}]")
            i += 1
            continue

        if stripped.startswith(">"):
            para = doc.add_paragraph()
            para.paragraph_format.left_indent = Cm(0.6)
            text = stripped.lstrip("> ").strip()
            add_inline(para, text)
            for run in para.runs:
                run.italic = True; run.font.color.rgb = GREY
            i += 1
            continue

        if re.match(r"^[-*]\s+", stripped):
            indent = len(line) - len(line.lstrip())
            style = "List Bullet 2" if indent >= 2 else "List Bullet"
            para = doc.add_paragraph(style=style)
            add_inline(para, re.sub(r"^[-*]\s+", "", stripped))
            i += 1
            continue

        if re.match(r"^\d+\.\s+", stripped):
            para = doc.add_paragraph(style="List Number")
            add_inline(para, re.sub(r"^\d+\.\s+", "", stripped))
            i += 1
            continue

        if set(stripped) <= {"-"} and len(stripped) >= 3:
            i += 1
            continue

        para = doc.add_paragraph()
        add_inline(para, stripped)
        last_paragraph = stripped
        i += 1
    if table_lines:
        flush_table()


def markdown_to_docx(markdown_text: str, out_path: str | Path, chapters: list[str] | None = None) -> Path:
    doc = Document()
    setup_styles(doc)
    setup_page(doc)
    title_page(doc)
    contents_page(doc)
    counters = {"table": 0, "figure": 0}
    blocks = chapters if chapters is not None else [markdown_text]
    for index, chapter in enumerate(blocks):
        if index:
            doc.add_page_break()
        convert_chapter(doc, chapter, counters)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--md", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    path = markdown_to_docx(Path(args.md).read_text(encoding="utf-8"), args.out)
    print(f"docx written: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
