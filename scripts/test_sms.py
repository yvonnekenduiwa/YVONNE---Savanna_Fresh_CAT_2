"""Exercise the SMS notification path exactly as the pipeline does.

With full sandbox configuration (AT_API_KEY, AT_USERNAME, AT_RECIPIENT_PHONE)
this calls the Africa's Talking sandbox API. Without a recipient it uses the
clearly-labelled local simulation instead - it never invents a phone number.

The API key is never printed.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.alerts.notifier import build_provider  # noqa: E402
from app.common.config import get_settings  # noqa: E402

MESSAGE = "SAVANNA FRESH test message from the BIT 2401 cold-chain monitor. If you see this, the SMS path works."


def probe_credentials(settings) -> int:
    """Verify the API key without sending anything: an empty recipient is always rejected."""
    import requests
    url = f"{settings.at_base_url.rstrip('/')}/version1/messaging"
    headers = {"apiKey": settings.at_api_key, "Accept": "application/json"}
    data = {"username": settings.at_username, "to": "", "message": "credential probe - never delivered"}
    try:
        resp = requests.post(url, headers=headers, data=data, timeout=20)
    except requests.RequestException as exc:
        print("credential probe failed (network):", exc)
        return 1
    body = resp.text.replace(settings.at_api_key, "***")
    print("credential probe HTTP", resp.status_code)
    print(body[:300])
    # 400 with 'provide the phone numbers' means the key was accepted; 401/403 means it was not.
    if resp.status_code in (401, 403):
        print("=> API key was REJECTED")
        return 1
    print("=> API key accepted by the Africa's Talking sandbox (no SMS was sent)")
    return 0


def main() -> int:
    settings = get_settings()
    if "--probe-credentials" in sys.argv:
        if not settings.at_api_key:
            print("AT_API_KEY not configured")
            return 1
        return probe_credentials(settings)
    provider = build_provider(settings)
    print("SMS provider selected:", provider.name)
    print("Africa's Talking username:", settings.at_username or "(not set)")
    print("API key configured:", bool(settings.at_api_key), "(value never shown)")
    print("Recipient configured:", bool(settings.at_recipient_phone))
    print()

    result = provider.send(settings.at_recipient_phone or None, MESSAGE)
    print("status       :", result.status)
    print("provider     :", result.provider)
    print("api_status   :", result.api_status)
    print("recipient    :", result.recipient or "(none)")
    print("response     :", (result.response or "")[:300])
    if result.error:
        print("error        :", result.error)

    if result.status == "SIMULATED":
        print()
        print("NOTE: no Africa's Talking API call was made. Set AT_RECIPIENT_PHONE")
        print("(and a valid AT_API_KEY) in .env, then run this script again to")
        print("exercise the sandbox. Sandbox messages are simulated by Africa's")
        print("Talking and do not prove delivery to a handset.")
    return 0 if result.status in ("SENT", "SIMULATED") else 1


if __name__ == "__main__":
    raise SystemExit(main())
