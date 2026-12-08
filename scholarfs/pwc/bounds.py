"""The inclusive UTC publication dates of a feed."""

from datetime import date, timedelta


def bounds(days: int | None, today: date) -> dict[str, str]:
    """Return ``published_after`` and ``published_before`` for the last ``days`` dates.

    Both bounds are inclusive and ``today`` is the upper one, so seven days
    ending 8 December start on 2 December. ``None`` gives no bounds.
    """
    if days is None:
        return {}
    start = today - timedelta(days=days - 1)
    return {"published_after": start.isoformat(), "published_before": today.isoformat()}
