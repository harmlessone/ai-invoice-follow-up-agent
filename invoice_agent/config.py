from __future__ import annotations

import os
from dataclasses import dataclass


def _integer(source: dict[str, str], name: str, default: int, minimum: int = 1) -> int:
    try:
        value = int(source.get(name, str(default)))
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return value


@dataclass(frozen=True, slots=True)
class Settings:
    environment: str = "development"
    database_path: str = "data/invoice_agent.db"
    api_key: str | None = None
    webhook_secret: str | None = None
    identity_key: str = "development-identity-key"
    max_request_bytes: int = 65_536
    rate_limit_per_minute: int = 60
    max_reminders: int = 3
    reminder_interval_days: int = 3
    company_name: str = "Optimus Demo Services"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


def load_settings(environ: dict[str, str] | None = None) -> Settings:
    source = dict(os.environ if environ is None else environ)
    environment = source.get("ENVIRONMENT", "development").lower().strip()
    if environment not in {"development", "test", "production"}:
        raise ValueError("ENVIRONMENT must be development, test, or production")
    api_key = source.get("API_KEY") or None
    webhook_secret = source.get("WEBHOOK_SECRET") or None
    identity_key = source.get("IDENTITY_KEY", "development-identity-key")
    if environment == "production":
        for name, value in {
            "API_KEY": api_key,
            "WEBHOOK_SECRET": webhook_secret,
            "IDENTITY_KEY": identity_key,
        }.items():
            if value is None or len(value) < 32:
                raise ValueError(f"{name} must contain at least 32 characters in production")
    return Settings(
        environment=environment,
        database_path=source.get("DATABASE_PATH", "data/invoice_agent.db"),
        api_key=api_key,
        webhook_secret=webhook_secret,
        identity_key=identity_key,
        max_request_bytes=_integer(source, "MAX_REQUEST_BYTES", 65_536, 1_024),
        rate_limit_per_minute=_integer(source, "RATE_LIMIT_PER_MINUTE", 60),
        max_reminders=_integer(source, "MAX_REMINDERS", 3),
        reminder_interval_days=_integer(source, "REMINDER_INTERVAL_DAYS", 3),
        company_name=source.get("COMPANY_NAME", "Optimus Demo Services").strip() or "Optimus Demo Services",
    )
