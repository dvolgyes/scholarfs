"""The metric directions that the pages of a leaderboard report."""

from typing import Any


def directions(pages: list[dict[str, Any]]) -> dict[str, str]:
    """Return one direction per metric name; pages that disagree give ``conflicting``."""
    seen: dict[str, set[str]] = {}
    for page in pages:
        for name, value in (page.get("metric_directions") or {}).items():
            seen.setdefault(str(name), set()).add(str(value))
    return {
        name: values.pop() if len(values) == 1 else "conflicting"
        for name, values in seen.items()
    }
