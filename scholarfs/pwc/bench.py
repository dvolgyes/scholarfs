"""One generation of a benchmark leaderboard."""

from collections.abc import Callable
from datetime import datetime
from typing import Any

from scholarfs.pwc.benchpages import benchpages
from scholarfs.pwc.client import Client
from scholarfs.pwc.directions import directions
from scholarfs.pwc.keyed import keyed
from scholarfs.stamp import stamp

HEADER = ("benchmark", "metric_note", "ranking_note", "evaluation_count")


def bench(client: Client, key: str, *, clock: Callable[[], datetime]) -> dict[str, Any]:
    """Return every accessible page of dataset ``key`` as one generation.

    The page-1 fields describe the dataset. A failed or capped page, or
    two versions of one evaluation, make the generation partial.

    Args:
        client: The MCP client.
        key: The dataset catalog ID.
        clock: The current time.

    Returns:
        The page-1 fields, ``results``, ``pages``, ``coverage``,
        ``reasons`` and the ``first`` and ``last`` fetch times.
    """
    first = stamp(clock())
    found, reasons = benchpages(client, key)
    rows = [row for page in found for row in page.get("evaluations") or []]
    results, conflicts = keyed(rows, key)
    if conflicts:
        reasons.append({"reason": "two versions of one evaluation", "keys": conflicts})
    return {k: found[0].get(k) for k in HEADER} | {
        "metric_directions": directions(found),
        "results": results,
        "pages": len(found),
        "coverage": "partial" if reasons else "complete",
        "reasons": reasons,
        "first": first,
        "last": stamp(clock()),
    }
