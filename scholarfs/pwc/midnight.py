"""The age limit that keeps a snapshot for its UTC date."""

from datetime import UTC, datetime


def midnight(now: datetime) -> float:
    """Return the seconds since the start of the UTC date of ``now``.

    A snapshot younger than this was fetched on the same UTC date.
    """
    utc = now.astimezone(UTC)
    return (
        utc - utc.replace(hour=0, minute=0, second=0, microsecond=0)
    ).total_seconds()
