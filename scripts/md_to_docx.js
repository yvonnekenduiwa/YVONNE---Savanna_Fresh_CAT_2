/**
 * Markdown -> DOCX converter for the Savanna Fresh final report.
 *
 * Supports the subset used in docs/FINAL_REPORT.md:
 *   #/##/###/#### headings, paragraphs, **bold**, *italic*, `code`,
 *   - bullets, 1. numbered lists, GFM tables, fenced code blocks,
 *   ![caption](image path) figures, > blockquotes, \pagebreak,
 *   {{TOC}}, {{LOF}} (list of figures), {{LOT}} (list of tables).
 *
 * Usage: node scripts/md_to_docx.js docs/FINAL_REPORT.md "Final Documentation/Savanna_Fresh_Final_Project_Report.docx"
 */
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell,
  WidthType, ImageRun, PageBreak, Header, Footer, PageNumber, TableOfContents, BorderStyle,
  LevelFormat, ShadingType, convertInchesToTwip,
} = require("docx");

const FONT = "Segoe UI";
const MONO = "Consolas";
const INK = "102A3A";
const MUTED = "5C7284";
const ACCENT = "0B6E8A";
const TABLE_WIDTH = 9026; // DXA for A4 with 1" margins

const source = process.argv[2];
const target = process.argv[3];
if (!source || !target) {
  console.error("usage: node scripts/md_to_docx.js <input.md> <output.docx>");
  process.exit(2);
}
const sourceDir = path.dirname(path.resolve(source));
const lines = fs.readFileSync(source, "utf8").split(/\r?\n/);

// Pre-scan captions so the static List of Figures / List of Tables can be
// emitted before the content they reference.
const figureCaptions = [];
const tableCaptions = [];
for (const l of lines) {
  const fm = l.match(/^!\[(.*)\]\(.*\)\s*$/);
  if (fm) figureCaptions.push(fm[1]);
  const tm = l.match(/^Table:\s+(.*)$/);
  if (tm) tableCaptions.push(tm[1]);
}
let figureIndex = 0;
let tableIndex = 0;

// ---------------------------------------------------------------------------
// Inline formatting
// ---------------------------------------------------------------------------
function inlineRuns(text, base = {}) {
  const runs = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g;
  let last = 0;
  let m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) runs.push(new TextRun({ text: text.slice(last, m.index), ...base }));
    const token = m[0];
    if (token.startsWith("**")) runs.push(new TextRun({ text: token.slice(2, -2), bold: true, ...base }));
    else if (token.startsWith("`")) runs.push(new TextRun({ text: token.slice(1, -1), font: MONO, ...base }));
    else runs.push(new TextRun({ text: token.slice(1, -1), italics: true, ...base }));
    last = m.index + token.length;
  }
  if (last < text.length) runs.push(new TextRun({ text: text.slice(last), ...base }));
  return runs.length ? runs : [new TextRun({ text: "", ...base })];
}

function para(text, opts = {}) {
  return new Paragraph({ children: inlineRuns(text), spacing: { after: 160, line: 276 }, ...opts });
}

function sectionTitle(text) {
  return new Paragraph({
    spacing: { before: 240, after: 160 },
    children: [new TextRun({ text, size: 30, bold: true, color: INK })],
  });
}

// ---------------------------------------------------------------------------
// Block parsing
// ---------------------------------------------------------------------------
const children = [];
let i = 0;


function parseTable(rows) {
  const header = rows[0].map((c) => c.trim());
  const body = rows.slice(1).filter((r) => !r.every((c) => /^:?-+:?$/.test(c.trim())));
  const cols = header.length;
  const colWidth = Math.floor(TABLE_WIDTH / cols);
  const mkCell = (text, bold) => new TableCell({
    width: { size: colWidth, type: WidthType.DXA },
    shading: bold ? { type: ShadingType.CLEAR, fill: "EEF3F6" } : undefined,
    margins: { top: 60, bottom: 60, left: 90, right: 90 },
    children: [new Paragraph({
      spacing: { after: 0 },
      children: inlineRuns(text, { size: 17, bold }),
    })],
  });
  const rowsOut = [
    new TableRow({ tableHeader: true, children: header.map((h) => mkCell(h, true)) }),
    ...body.map((r) => new TableRow({
      children: Array.from({ length: cols }, (_, c) => mkCell(r[c] ?? "", false)),
    })),
  ];
  children.push(new Table({
    rows: rowsOut,
    width: { size: TABLE_WIDTH, type: WidthType.DXA },
    columnWidths: Array(cols).fill(colWidth),
  }));
  children.push(new Paragraph({ text: "", spacing: { after: 120 } }));
}

function parseFigure(caption, relPath) {
  const abs = path.resolve(sourceDir, relPath);
  if (!fs.existsSync(abs)) {
    children.push(para(`[MISSING FIGURE: ${relPath}]`));
    return;
  }
  const data = fs.readFileSync(abs);
  // PNG dimensions from the IHDR chunk so the aspect ratio is preserved.
  const width = data.readUInt32BE(16);
  const height = data.readUInt32BE(20);
  const drawWidth = 560;
  const drawHeight = Math.round((height / width) * drawWidth);
  figureIndex += 1;
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 120, after: 60 },
    children: [new ImageRun({ data, type: "png", transformation: { width: drawWidth, height: drawHeight } })],
  }));
  children.push(new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 200 },
    children: [new TextRun({ text: `Figure ${figureIndex}. ${caption}`, italics: true, size: 18, color: MUTED })],
  }));
}

while (i < lines.length) {
  const line = lines[i];

  if (/^```/.test(line)) {
    const block = [];
    i += 1;
    while (i < lines.length && !/^```/.test(lines[i])) { block.push(lines[i]); i += 1; }
    i += 1;
    for (const codeLine of block) {
      children.push(new Paragraph({
        spacing: { after: 0 },
        shading: { type: ShadingType.CLEAR, fill: "F4F6F8" },
        children: [new TextRun({ text: codeLine || " ", font: MONO, size: 16 })],
      }));
    }
    children.push(new Paragraph({ text: "", spacing: { after: 120 } }));
    continue;
  }

  if (/^\{\{TOC\}\}/.test(line)) {
    children.push(sectionTitle("Table of Contents"));
    children.push(new TableOfContents("Table of Contents", { hyperlink: true, headingStyleRange: "1-3" }));
    children.push(new Paragraph({ children: [new PageBreak()] }));
    i += 1;
    continue;
  }
  if (/^\{\{LOF\}\}/.test(line)) {
    children.push(sectionTitle("List of Figures"));
    figureCaptions.forEach((cap, idx) => {
      children.push(new Paragraph({
        spacing: { after: 60 },
        children: [new TextRun({ text: `Figure ${idx + 1}. `, bold: true, size: 19 }),
                   new TextRun({ text: cap, size: 19 })],
      }));
    });
    children.push(new Paragraph({ children: [new PageBreak()] }));
    i += 1;
    continue;
  }
  if (/^\{\{LOT\}\}/.test(line)) {
    children.push(new Paragraph({ text: "List of Tables", heading: HeadingLevel.HEADING_1 }));
    if (!tableCaptions.length) {
      children.push(para("The report contains no numbered tables."));
    }
    tableCaptions.forEach((cap, idx) => {
      children.push(new Paragraph({
        spacing: { after: 60 },
        children: [new TextRun({ text: `Table ${idx + 1}. `, bold: true, size: 19 }),
                   new TextRun({ text: cap, size: 19 })],
      }));
    });
    children.push(new Paragraph({ children: [new PageBreak()] }));
    i += 1;
    continue;
  }

  if (/^\\pagebreak/.test(line)) {
    children.push(new Paragraph({ children: [new PageBreak()] }));
    i += 1;
    continue;
  }

  let m;
  if ((m = line.match(/^(#{1,4})\s+(.*)$/))) {
    const level = m[1].length;
    const text = m[2].trim();
    const heading = [HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3, HeadingLevel.HEADING_4][level - 1];
    children.push(new Paragraph({
      heading, children: inlineRuns(text),
      pageBreakBefore: level === 1 && children.length > 0,
      spacing: { before: level === 1 ? 0 : 280, after: 140 },
    }));
    i += 1;
    continue;
  }

  if (/^\s*\|/.test(line)) {
    const rows = [];
    while (i < lines.length && /^\s*\|/.test(lines[i])) {
      rows.push(lines[i].trim().replace(/^\||\|$/g, "").split("|"));
      i += 1;
    }
    parseTable(rows);
    continue;
  }

  if ((m = line.match(/^!\[(.*)\]\((.*)\)\s*$/))) {
    parseFigure(m[1], m[2]);
    i += 1;
    continue;
  }

  if ((m = line.match(/^[-*]\s+(.*)$/))) {
    children.push(new Paragraph({
      children: inlineRuns(m[1]),
      numbering: { reference: "bullets", level: 0 },
      spacing: { after: 80 },
    }));
    i += 1;
    continue;
  }

  if ((m = line.match(/^\d+\.\s+(.*)$/))) {
    children.push(new Paragraph({
      children: inlineRuns(m[1]),
      numbering: { reference: "numbers", level: 0 },
      spacing: { after: 80 },
    }));
    i += 1;
    continue;
  }

  if ((m = line.match(/^>\s?(.*)$/))) {
    children.push(new Paragraph({
      children: inlineRuns(m[1], { italics: true, color: MUTED }),
      indent: { left: 420 },
      border: { left: { style: BorderStyle.SINGLE, size: 12, color: ACCENT, space: 12 } },
      spacing: { after: 160 },
    }));
    i += 1;
    continue;
  }

  if ((m = line.match(/^Table:\s+(.*)$/))) {
    tableIndex += 1;
    children.push(new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 200 },
      children: [new TextRun({ text: `Table ${tableIndex}. ${m[1]}`, italics: true, size: 18, color: MUTED })],
    }));
    i += 1;
    continue;
  }

  if (!line.trim()) { i += 1; continue; }
  if (/^---+$/.test(line.trim())) {
    children.push(new Paragraph({
      border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "DDDDDD", space: 1 } },
      spacing: { after: 160 },
    }));
    i += 1;
    continue;
  }

  children.push(para(line));
  i += 1;
}

// ---------------------------------------------------------------------------
// Document
// ---------------------------------------------------------------------------
const doc = new Document({
  creator: "Savanna Fresh Cold-Chain Monitoring project",
  title: "Savanna Fresh Final Project Report",
  description: "BIT 2401 Advanced Business Intelligence - Assignment 2",
  styles: {
    default: {
      document: { run: { font: FONT, size: 21, color: "1F1F1F" } },
    },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 30, bold: true, color: INK },
        paragraph: { spacing: { before: 240, after: 160 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 25, bold: true, color: ACCENT },
        paragraph: { spacing: { before: 220, after: 120 }, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 22, bold: true, color: INK },
        paragraph: { spacing: { before: 180, after: 100 }, outlineLevel: 2 } },
      { id: "Heading4", name: "Heading 4", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 21, bold: true, color: MUTED },
        paragraph: { spacing: { before: 160, after: 80 }, outlineLevel: 3 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•",
        alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 420, hanging: 240 } } } }] },
      { reference: "numbers", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.",
        alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 420, hanging: 240 } } } }] },
    ],
  },
  features: { updateFields: true },
  sections: [{
    properties: {
      page: {
        size: { width: 11906, height: 16838 }, // A4
        margin: {
          top: convertInchesToTwip(0.9), bottom: convertInchesToTwip(0.9),
          left: convertInchesToTwip(1.0), right: convertInchesToTwip(1.0),
        },
      },
    },
    headers: {
      default: new Header({
        children: [new Paragraph({
          alignment: AlignmentType.RIGHT,
          children: [new TextRun({ text: "Savanna Fresh Cold-Chain Monitoring · BIT 2401", size: 16, color: MUTED })],
        })],
      }),
    },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          alignment: AlignmentType.CENTER,
          children: [new TextRun({ text: "Page ", size: 16, color: MUTED }),
                     new TextRun({ children: [PageNumber.CURRENT], size: 16, color: MUTED }),
                     new TextRun({ text: " of ", size: 16, color: MUTED }),
                     new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, color: MUTED })],
        })],
      }),
    },
    children,
  }],
});

fs.mkdirSync(path.dirname(path.resolve(target)), { recursive: true });
Packer.toBuffer(doc).then((buffer) => {
  fs.writeFileSync(target, buffer);
  console.log(`wrote ${target} (${buffer.length} bytes, ${figureIndex} figures, ${tableIndex} tables)`);
});

