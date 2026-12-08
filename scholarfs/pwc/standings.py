"""The standings of one metric on one leaderboard."""

from collections import Counter
from typing import Any

from scholarfs.pwc.competition import competition
from scholarfs.pwc.sortable import sortable


def standings(
    results: list[dict[str, Any]], metric: str, direction: str | None
) -> tuple[list[tuple[int, str]], dict[str, str]]:
    """Return the ranked keys and the unranked keys with reasons.

    Rows of the split and shots that most rows report form the ranked
    track; a row of another track is unranked, so incompatible splits
    never share a rank.

    Args:
        results: The keyed rows of the task.
        metric: The exact metric name.
        direction: The reported direction.

    Returns:
        ``(rank, key)`` in rank order, and the unranked reasons.
    """
    scored, unranked = sortable(results, metric, direction)
    if not scored:
        return [], unranked
    counts = Counter(track for *_, track in scored)
    main = min(counts, key=lambda t: (-counts[t], t != (None, None), repr(t)))
    for _, key, track in scored:
        if track != main:
            unranked[key] = f"another track: split={track[0]!r}, shots={track[1]!r}"
    kept = [(value, key) for value, key, track in scored if track == main]
    return competition(kept, str(direction)), unranked
