"""Repair double-encoded UTF-8 (mojibake) in text files.

Some files were rewritten by Windows PowerShell, which read UTF-8 as cp1252.
Re-encoding the text to cp1252 and decoding as UTF-8 restores the original,
but only when that round-trip is clean - otherwise the file is left alone.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUFFIXES = {".py", ".ps1", ".md", ".sql", ".toml", ".ini", ".js"}
SKIP_DIRS = {".venv", "vendor", "data", "logs", "node_modules", "__pycache__", ".pytest_cache"}


def looks_mojibake(text: str) -> bool:
    return "Â" in text or "â€" in text or "Ã" in text


def repair(text: str) -> str | None:
    try:
        return text.encode("cp1252").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return None


def repair_lines(text: str) -> str:
    """Repair mojibake line by line: one unrecoverable line does not block the rest."""
    out = []
    for line in text.splitlines(keepends=True):
        if looks_mojibake(line):
            fixed = repair(line)
            out.append(fixed if fixed is not None else line)
        else:
            out.append(line)
    return "".join(out)


def main() -> int:
    fixed = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in SUFFIXES:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        raw = path.read_bytes()
        text = raw.decode("utf-8-sig")
        changed = False
        if raw.startswith(b"\xef\xbb\xbf"):
            # Streamlit mis-renders non-ASCII text when the script has a BOM.
            changed = True
        if looks_mojibake(text):
            repaired = repair_lines(text)
            if repaired != text:
                text = repaired
                changed = True
        if changed:
            path.write_text(text, encoding="utf-8")  # never writes a BOM
            fixed.append(str(path.relative_to(ROOT)))
    print("repaired:" if fixed else "nothing to repair")
    for f in fixed:
        print(" ", f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
