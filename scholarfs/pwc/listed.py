"""A comma-separated list for a Markdown line."""

from collections.abc import Iterable


def listed(values: Iterable[str] | None) -> str:
    """Return ``values`` joined by commas; ``none`` when there are none."""
    return ", ".join(values or []) or "none"
