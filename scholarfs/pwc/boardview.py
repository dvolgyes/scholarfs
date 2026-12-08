"""The ``ranking.json`` of one metric board."""

from typing import Any

from scholarfs.pwc.board import board
from scholarfs.pwc.snapshot import Snapshot
from scholarfs.pwc.staleness import staleness


def boardview(found: Snapshot, scope: dict[str, Any], metric: str) -> dict[str, Any]:
    """Return the board of ``metric`` with its scope, fetch times, notes and staleness.

    Args:
        found: The leaderboard generation.
        scope: The task and dataset.
        metric: The exact metric name.

    Returns:
        The view.
    """
    data = found.data
    return board(data, scope["task"]["id"], metric) | {
        "scope": scope,
        "metric_note": data.get("metric_note"),
        "ranking_note": data.get("ranking_note"),
        "fetched": found.fetched,
        "fetch_times": {"first": data["first"], "last": data["last"]},
        "stale": staleness(found),
        "source": "mcp:get_benchmark",
        "ranking": "local competition ranks of the rows attributed to this task alone",
    }
