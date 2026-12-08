"""The standings of one metric for one task and dataset."""

from typing import Any

from scholarfs.pwc.attributed import attributed
from scholarfs.pwc.sortable import USABLE
from scholarfs.pwc.standings import standings
from scholarfs.pwc.upstream import upstream

SOURCE = "mcp_name_heuristic"
PENDING = "ranks not final: the leaderboard pages are partial"
UNCLEAR = "rows without a task attribution"


def board(data: dict[str, Any], task: str, metric: str) -> dict[str, Any]:
    """Return the ranked and unranked keys of ``metric``, with coverage and its reasons.

    Only rows of task ``task`` are ranked. An unclear row that reports the
    metric makes the board partial but leaves its ranks. A partial
    generation sets no rank: its rows are unranked with the reason.

    Args:
        data: The leaderboard generation.
        task: The task catalog ID.
        metric: The exact metric name.

    Returns:
        The board, without the view that shows it.
    """
    own, unclear = attributed(data["results"], task, metric)
    direction = data["metric_directions"].get(metric)
    ranked, unranked = standings(own, metric, direction)
    final = data["coverage"] == "complete"
    ranks = {key: rank if final else None for rank, key in ranked}
    unranked |= {} if final else dict.fromkeys(ranks, PENDING)
    reasons = data["reasons"] + (
        [{"reason": UNCLEAR, "keys": unclear}] if unclear else []
    )
    return {
        "metric": {"name": metric, "metric_id": None},
        "direction": direction if direction in USABLE else None,
        "direction_reported": direction,
        "direction_source": SOURCE,
        "coverage": "complete" if final and not unclear else "partial",
        "reasons": reasons,
        "ranks_final": final,
        "ids": list(ranks),
        "ranks": ranks,
        "unranked": unranked,
        "upstream_ranks": upstream(
            [r for r in own if r["key"] in ranks.keys() | unranked.keys()], task
        ),
    }
