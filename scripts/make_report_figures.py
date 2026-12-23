"""Draw the CAT 2 report figures (architecture and star schema) with Pillow.

Usage: python scripts/make_report_figures.py
Output: docs/figures/cat2_architecture.png, docs/figures/cat2_star_schema.png
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "figures"

FONTS = Path(r"C:\Windows\Fonts")
GREEN = (20, 83, 45)
LIGHT_GREEN = (240, 253, 244)
GREY = (107, 114, 128)
DARK = (31, 41, 55)
AMBER = (180, 83, 9)
AMBER_LIGHT = (255, 251, 235)
BLUE = (30, 64, 175)
BLUE_LIGHT = (239, 246, 255)
WHITE = (255, 255, 255)


def font(size: int, bold: bool = False):
    name = "segoeuib.ttf" if bold else "segoeui.ttf"
    return ImageFont.truetype(str(FONTS / name), size)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, width: int) -> list[str]:
    words, lines, current = text.split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textlength(candidate, font=fnt) <= width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def box(draw, xy, title, lines=(), fill=LIGHT_GREEN, border=GREEN, title_color=GREEN,
        body_color=DARK, title_size=22, body_size=16, radius=12):
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=border, width=3)
    f_title, f_body = font(title_size, True), font(body_size)
    y = y0 + 12
    for line in wrap(draw, title, f_title, (x1 - x0) - 24):
        draw.text((x0 + 12, y), line, font=f_title, fill=title_color)
        y += title_size + 6
    for line in lines:
        for wrapped in wrap(draw, line, f_body, (x1 - x0) - 24):
            draw.text((x0 + 12, y), wrapped, font=f_body, fill=body_color)
            y += body_size + 5


def arrow(draw, start, end, color=GREY, width=3):
    draw.line([start, end], fill=color, width=width)
    (x0, y0), (x1, y1) = start, end
    dx, dy = x1 - x0, y1 - y0
    length = max((dx * dx + dy * dy) ** 0.5, 1)
    ux, uy = dx / length, dy / length
    size = 12
    left = (x1 - ux * size - uy * size * 0.6, y1 - uy * size + ux * size * 0.6)
    right = (x1 - ux * size + uy * size * 0.6, y1 - uy * size - ux * size * 0.6)
    draw.polygon([end, left, right], fill=color)


def heading(draw, x, y, text, color=GREY):
    draw.text((x, y), text, font=font(18, True), fill=color)


def architecture() -> Path:
    image = Image.new("RGB", (1800, 980), WHITE)
    draw = ImageDraw.Draw(image)

    columns = [
        (40, 380, "DATA SOURCES"),
        (460, 340, "INGESTION (EXISTING, VERIFIED)"),
        (840, 460, "ANALYTICAL PLANE (NEW)"),
        (1340, 420, "SERVING"),
    ]
    for x, w, title in columns:
        heading(draw, x, 24, title)
        draw.line([(x, 52), (x + w, 52)], fill=(209, 213, 219), width=2)

    # Sources
    box(draw, (40, 90, 420, 170), "IoT sensor simulator", ["6 sensors · 4 rooms · 3 branches · simulated"], title_size=20)
    box(draw, (40, 200, 420, 270), "Fleet registry", ["branches · storage rooms · sensors"], title_size=20)
    box(draw, (40, 300, 420, 390), "Commercial reference data", ["SYNTHETIC: suppliers · products · sales · logistics · spoilage"], title_size=20)
    box(draw, (40, 420, 420, 510), "Operational logs", ["late · duplicate · rejected · latency · heartbeats"], title_size=20)
    draw.text((40, 530), "Fleet, commercial and log data are loaded", font=font(14), fill=GREY)
    draw.text((40, 550), "into the analytical plane (right).", font=font(14), fill=GREY)

    # Ingestion
    box(draw, (460, 90, 800, 180), "Apache Kafka 4.4", ["3 topics · 3 partitions · KRaft"], title_size=20)
    box(draw, (460, 220, 800, 330), "Stream processor", ["validate · dedupe · event-time windows", "watermark · breach state machine", "one SMS per confirmed incident"], title_size=20)
    box(draw, (460, 380, 800, 480), "coldchain.db (SQLite)", ["operational source of truth", "read-only for analytics"], title_size=20, fill=BLUE_LIGHT, border=BLUE, title_color=BLUE)

    # Analytics plane
    box(draw, (840, 90, 1300, 165), "Bronze - 13 models", ["raw copies from a consistent snapshot"], title_size=20)
    box(draw, (840, 195, 1300, 270), "Silver - 9 models", ["conformed · typed · deduplicated · masked"], title_size=20)
    box(draw, (840, 300, 1300, 390), "Gold - 16 models", ["star schema · SCD2 dimensions", "facts · marts · point-in-time joins"], title_size=20)
    box(draw, (840, 420, 1300, 500), "Semantic layer", ["19 metrics (16 certified) · KPI dictionary"], title_size=20, fill=AMBER_LIGHT, border=AMBER, title_color=AMBER)
    box(draw, (840, 530, 1300, 600), "analytics.db (SQLite)", ["separate · disposable · rebuildable"], title_size=20)

    # Serving
    box(draw, (1340, 440, 1760, 520), "Streamlit console", ["10 pages (9 original + Business KPIs)"], title_size=20)
    box(draw, (1340, 560, 1760, 640), "Power BI report", ["CONDITIONAL - DEC-02 (deferred)"], title_size=20, fill=(249, 250, 251), border=GREY, title_color=GREY)
    box(draw, (1340, 680, 1760, 750), "KPI dictionary", ["generated from definitions"], title_size=20)

    # Arrows (kept local: no line crosses a box)
    arrow(draw, (420, 130), (460, 130))
    arrow(draw, (630, 180), (630, 220))
    arrow(draw, (630, 330), (630, 380))
    # coldchain.db -> Bronze, routed through the gutter between the columns
    draw.line([(800, 430), (820, 430), (820, 128), (840, 128)], fill=GREY, width=3)
    draw.polygon([(840, 128), (828, 122), (828, 134)], fill=GREY)
    arrow(draw, (1070, 165), (1070, 195))
    arrow(draw, (1070, 270), (1070, 300))
    arrow(draw, (1070, 390), (1070, 420))
    arrow(draw, (1070, 500), (1070, 530))
    arrow(draw, (1300, 460), (1340, 480))
    arrow(draw, (1300, 480), (1340, 600))
    arrow(draw, (1300, 495), (1340, 715))

    # Governance band
    draw.rounded_rectangle((40, 660, 1300, 790), radius=14, fill=(249, 250, 251), outline=(209, 213, 219), width=3)
    draw.text((60, 675), "GOVERNANCE (cross-cutting, implemented in P4)", font=font(20, True), fill=GREEN)
    draw.text((60, 712), "classification · RBAC / row-level scope / masking · small-cell suppression · lineage · audit log · "
                        "data-quality tests · Kenya DPA mapping · Ethics Charter", font=font(17), fill=DARK)

    draw.text((40, 920), "Figure: Savanna Fresh CAT 2 target architecture. The operational path is unchanged; "
                        "the analytical plane is additive.", font=font(15), fill=GREY)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "cat2_architecture.png"
    image.save(path)
    return path


def star_schema() -> Path:
    image = Image.new("RGB", (1800, 980), WHITE)
    draw = ImageDraw.Draw(image)

    draw.text((30, 20), "STAR SCHEMA - two constellations (other facts: window, incident, notification, latency)",
              font=font(18, True), fill=GREY)

    def star(cx, cy, fact_title, fact_lines, dims):
        # Lines first, boxes on top, so connectors appear to leave the edges.
        for dx, dy, title, lines in dims:
            draw.line([(cx + dx, cy + dy), (cx, cy)], fill=(156, 163, 175), width=2)
        for dx, dy, title, lines in dims:
            x, y = cx + dx, cy + dy
            box(draw, (x - 130, y - 55, x + 130, y + 55), title, lines, title_size=17, body_size=13)
        box(draw, (cx - 150, cy - 65, cx + 150, cy + 65), fact_title, fact_lines,
            fill=AMBER_LIGHT, border=AMBER, title_color=AMBER, title_size=19, body_size=13)

    star(450, 480, "fact_temperature_event",
         ["grain: one row per event", "event_id PK · room/sensor/date keys", "temperature · in_target_range · is_late"],
         [(0, -230, "dim_date", ["date_key PK · date · year · month"]),
          (-290, 0, "dim_storage_room", ["SCD2 · target range · capacity"]),
          (290, 0, "dim_sensor", ["SCD2 · room assignment · type"]),
          (0, 230, "dim_branch", ["branch_key PK · branch_id · city"])])

    star(1350, 480, "fact_commercial_sales",
         ["grain: date x branch x product", "revenue · COGS · logistics · spoilage", "Gross Profit (2 definitions)"],
         [(0, -230, "dim_date", ["date_key PK · date · year · month"]),
          (-290, 0, "dim_product", ["product_key PK · product_id"]),
          (290, 0, "dim_supplier", ["SCD2 · name · county · certification"]),
          (0, 230, "dim_branch", ["branch_key PK · branch_id · city"])])

    draw.text((30, 930), "SCD2 dimensions keep validity intervals (valid_from, valid_to, is_current, version, change_hash); "
                        "facts join the version valid at event time.", font=font(15), fill=GREY)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "cat2_star_schema.png"
    image.save(path)
    return path


def main() -> int:
    for path in (architecture(), star_schema()):
        print(f"figure written: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
