"""The rows of a leaderboard that one task may rank."""

from typing import Any

from scholarfs.pwc.attribution import attribution


def attributed(
    results: list[dict[str, Any]], task: str, metric: str
) -> tuple[list[dict[str, Any]], list[str]]:
    """Return the rows of ``task`` alone, and the keys of unclear rows that report ``metric``."""
    own: list[dict[str, Any]] = []
    unclear: list[str] = []
    for result in results:
        side = attribution(result["evaluation"], task)
        if side == "own":
            own.append(result)
        elif side == "unclear" and metric in (
            result["evaluation"].get("metrics") or {}
        ):
            unclear.append(result["key"])
    return own, unclear
