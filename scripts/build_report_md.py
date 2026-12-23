"""Concatenate the report parts into docs/FINAL_REPORT.md using strict UTF-8.

PowerShell's Get-Content/Set-Content round trip is not encoding-safe on this
machine, so the report is assembled here instead.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "docs" / "report_parts"
OUT = ROOT / "docs" / "FINAL_REPORT.md"


def main() -> int:
    parts = sorted(PARTS.glob("*.md"))
    if not parts:
        raise SystemExit("no report parts found")
    text = "\r\n".join(p.read_text(encoding="utf-8") for p in parts)
    OUT.write_text(text, encoding="utf-8", newline="")
    print(f"assembled {len(parts)} parts -> {OUT} ({len(text)} chars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
