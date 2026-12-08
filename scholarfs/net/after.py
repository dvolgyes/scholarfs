"""The ``Retry-After`` header."""

from email.utils import mktime_tz, parsedate_tz


def after(header: str | None, *, now: float) -> float | None:
    """Return the seconds that a ``Retry-After`` value asks for.

    Args:
        header: The header value: seconds, or an HTTP date.
        now: The current UNIX time, for a date.

    Returns:
        The seconds, or ``None`` when the header is absent or unreadable.
    """
    text = (header or "").strip()
    if text.isascii() and text.isdigit():
        return float(text)
    parts = parsedate_tz(text)
    return None if parts is None else max(0.0, mktime_tz(parts) - now)
