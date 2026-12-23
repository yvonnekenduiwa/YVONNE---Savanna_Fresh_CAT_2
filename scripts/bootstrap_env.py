"""One-off helper: create the project .env from the Africa's Talking credential file.

The API key is copied between two local files and is never printed.
Run from the project root:  python scripts_bootstrap_env.py <credential-file>
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CRED_DEFAULT = PROJECT_ROOT / "Africa's _Talking-Sandbox._api_details.txt"


def read_credentials(path: Path) -> dict:
    creds = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if ":" in line:
            key, _, value = line.partition(":")
            creds[key.strip().lower()] = value.strip()
        elif "=" in line:
            key, _, value = line.partition("=")
            creds[key.strip().lower()] = value.strip()
    return creds


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else CRED_DEFAULT
    if not path.exists():
        print(f"credential file not found: {path}")
        return 1
    creds = read_credentials(path)
    api_key = creds.get("api", "")
    username = creds.get("username", "sandbox")
    if not api_key:
        print("no API key found in credential file")
        return 1

    env = PROJECT_ROOT / ".env"
    lines = []
    if env.exists():
        lines = [ln for ln in env.read_text(encoding="utf-8").splitlines()
                 if not ln.startswith(("AT_API_KEY=", "AT_USERNAME="))]
    lines += [f"AT_USERNAME={username}", f"AT_API_KEY={api_key}"]
    env.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f".env updated with AT_USERNAME={username} and a {len(api_key)}-character API key (not shown).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
