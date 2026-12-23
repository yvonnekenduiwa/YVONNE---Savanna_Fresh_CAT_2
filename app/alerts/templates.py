"""SMS message templates."""
from __future__ import annotations

from app.common.timeutil import nairobi_iso


def breach_sms(*, room_name: str, storage_room_id: str, branch_name: str, peak_temperature: float,
               threshold: float, started_at: str, incident_id: str) -> str:
    return (
        f"SAVANNA FRESH COLD-CHAIN ALERT: {room_name} ({storage_room_id}, {branch_name}) "
        f"stayed above {threshold:.1f}C for 5+ minutes. Peak {peak_temperature:.1f}C. "
        f"Since {nairobi_iso(started_at)}. Incident {incident_id}. Check the room now."
    )


def recovery_sms(*, room_name: str, storage_room_id: str, incident_id: str,
                 breach_seconds: float, resolved_at: str) -> str:
    minutes = int(breach_seconds // 60)
    return (
        f"SAVANNA FRESH COLD-CHAIN RECOVERY: {room_name} ({storage_room_id}) is back within range "
        f"after ~{minutes} min. Incident {incident_id} resolved at {nairobi_iso(resolved_at)}."
    )
