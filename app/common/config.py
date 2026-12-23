"""Central configuration loaded from environment / .env.

Secrets (Africa's Talking API key) are only ever read from the environment or
the local .env file; they are never hard-coded or logged.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"
LOG_DIR = PROJECT_ROOT / "logs"


def _load_dotenv() -> None:
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        # Do not override variables already set in the process environment.
        load_dotenv(env_file, override=False)


_load_dotenv()


def _env_str(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    return default if value is None or value == "" else value


def _resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class Settings:
    # --- Broker -----------------------------------------------------------
    kafka_bootstrap: str = field(default_factory=lambda: _env_str("KAFKA_BOOTSTRAP", "127.0.0.1:9092"))
    topic_events: str = field(default_factory=lambda: _env_str("TOPIC_EVENTS", "cold-chain-temperature-events"))
    topic_processed: str = field(default_factory=lambda: _env_str("TOPIC_PROCESSED", "cold-chain-processed-events"))
    topic_alerts: str = field(default_factory=lambda: _env_str("TOPIC_ALERTS", "cold-chain-alerts"))
    topic_partitions: int = field(default_factory=lambda: _env_int("TOPIC_PARTITIONS", 3))

    # --- Storage ----------------------------------------------------------
    db_path: Path = field(default_factory=lambda: _resolve_path(_env_str("DB_PATH", str(DATA_DIR / "coldchain.db"))))

    # --- Consumer ---------------------------------------------------------
    consumer_group: str = field(default_factory=lambda: _env_str("CONSUMER_GROUP", "cold-chain-processor"))

    # --- Event-time processing -------------------------------------------
    window_seconds: int = field(default_factory=lambda: _env_int("WINDOW_SECONDS", 300))
    allowed_out_of_orderness_seconds: int = field(
        default_factory=lambda: _env_int("ALLOWED_OUT_OF_ORDERNESS_SECONDS", 120)
    )

    # --- Breach detection -------------------------------------------------
    temperature_threshold_c: float = field(default_factory=lambda: _env_float("TEMPERATURE_THRESHOLD_C", 8.0))
    breach_sustain_seconds: int = field(default_factory=lambda: _env_int("BREACH_SUSTAIN_SECONDS", 300))

    # --- Africa's Talking SMS --------------------------------------------
    at_username: str = field(default_factory=lambda: _env_str("AT_USERNAME", "sandbox"))
    at_api_key: str = field(default_factory=lambda: _env_str("AT_API_KEY", ""))
    at_sender_id: str = field(default_factory=lambda: _env_str("AT_SENDER_ID", ""))
    at_recipient_phone: str = field(default_factory=lambda: _env_str("AT_RECIPIENT_PHONE", ""))
    at_base_url: str = field(
        default_factory=lambda: _env_str("AT_BASE_URL", "https://api.sandbox.africastalking.com")
    )
    sms_enabled: bool = field(default_factory=lambda: _env_bool("SMS_ENABLED", True))
    sms_max_retries: int = field(default_factory=lambda: _env_int("SMS_MAX_RETRIES", 2))

    def ensure_dirs(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        LOG_DIR.mkdir(parents=True, exist_ok=True)


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
        _settings.ensure_dirs()
    return _settings


def reset_settings_cache() -> None:
    """Used by tests when environment variables change."""
    global _settings
    _settings = None
