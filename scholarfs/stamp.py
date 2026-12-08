"""The UTC timestamp form of the state files."""

from datetime import UTC, datetime


def stamp(when: datetime) -> str:
    """Return ``when`` as ``YYYY-MM-DDTHH:MM:SSZ`` in UTC."""
    return when.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
