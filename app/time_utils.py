"""Normalize CSV strings and PostgreSQL timestamps before bounded sample analysis."""

from __future__ import annotations

from datetime import datetime, timezone


def as_utc_datetime(value: str | datetime) -> datetime:
    """Return a timezone-aware UTC value for consistent range comparisons."""
    parsed = value if isinstance(value, datetime) else datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def as_iso_z(value: str | datetime) -> str:
    """Render a normalized timestamp for API evidence."""
    return as_utc_datetime(value).isoformat().replace("+00:00", "Z")
