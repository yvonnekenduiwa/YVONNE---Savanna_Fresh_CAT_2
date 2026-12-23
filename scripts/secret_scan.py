"""Scan every Git-tracked file for credential material.

Prints file names only - never the secret value itself.

Usage:
    python scripts/secret_scan.py
Exit code 0 when clean, 1 when a tracked file contains a credential.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Values loaded from .env (never printed)
SECRET_ENV_NAMES = ["AT_API_KEY"]

# Generic high-risk patterns
PATTERNS = {
    "private key block": re.compile(rb"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "AWS access key": re.compile(rb"\bAKIA[0-9A-Z]{16}\b"),
    "generic bearer token": re.compile(rb"\bBearer\s+[A-Za-z0-9\-._~+/]{20,}"),
}


def env_secrets() -> dict[str, bytes]:
    values: dict[str, bytes] = {}
    env_file = PROJECT_ROOT / ".env"
    if not env_file.exists():
        return values
    for line in env_file.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name = name.strip()
        value = value.strip().strip('"').strip("'")
        if name in SECRET_ENV_NAMES and len(value) >= 8:
            values[name] = value.encode()
    return values


def main() -> int:
    try:
        tracked = subprocess.check_output(
            ["git", "ls-files"], cwd=PROJECT_ROOT, text=True
        ).splitlines()
    except (OSError, subprocess.CalledProcessError) as exc:
        print("secret scan needs a Git repository:", exc)
        return 2

    secrets = env_secrets()
    findings: list[tuple[str, str]] = []
    for rel in tracked:
        path = PROJECT_ROOT / rel
        try:
            data = path.read_bytes()
        except OSError:
            continue
        for name, value in secrets.items():
            if value in data:
                findings.append((rel, f"contains {name}"))
        for label, pattern in PATTERNS.items():
            if pattern.search(data):
                findings.append((rel, label))

    print(f"tracked files scanned: {len(tracked)}")
    print(f"secret values checked:  {', '.join(secrets) or 'none found in .env'}")
    if findings:
        print("FINDINGS:")
        for rel, what in findings:
            print(f"  {rel}: {what}")
        return 1
    print("result: CLEAN - no credential material in tracked files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
