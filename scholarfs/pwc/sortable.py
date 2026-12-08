"""The comparable scores of one metric."""

from typing import Any

from scholarfs.pwc.score import score

USABLE = ("higher", "lower")


def sortable(
    results: list[dict[str, Any]], metric: str, direction: str | None
) -> tuple[list[tuple[float, str, tuple[Any, Any]]], dict[str, str]]:
    """Return ``(value, key, track)`` per comparable row, and a reason per other row.

    Rows without ``metric`` are left out.

    Args:
        results: The keyed rows of the task.
        metric: The exact metric name.
        direction: The reported direction.

    Returns:
        The comparable scores and the unranked keys with their reasons.
    """
    scored, unranked = [], {}
    for result in results:
        metrics = result["evaluation"].get("metrics") or {}
        if metric not in metrics:
            continue
        value, key = score(metrics[metric]), result["key"]
        if direction not in USABLE:
            unranked[key] = f"no usable direction: {direction}"
        elif value is None:
            unranked[key] = f"not a finite number: {metrics[metric]!r}"
        else:
            row = result["evaluation"]
            scored.append((value, key, (row.get("split"), row.get("shots"))))
    return scored, unranked
