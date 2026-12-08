"""The rows of a leaderboard under their keys."""

import hashlib
import json
from typing import Any

from scholarfs.pwc.resultkey import resultkey


def keyed(
    rows: list[dict[str, Any]], dataset: str
) -> tuple[list[dict[str, Any]], list[str]]:
    """Return ``{"key", "evaluation"}`` per distinct row, and the conflicting keys.

    A repeated equal row is kept once. Two different rows under one
    evaluation ID are a conflict: the first is kept. Two different rows
    under one local key are told apart by a digest of the whole row.

    Args:
        rows: The evaluations of every page, in order.
        dataset: The dataset catalog ID.

    Returns:
        The keyed rows and the conflicting evaluation IDs.
    """
    found: dict[str, dict[str, Any]] = {}
    conflicts: list[str] = []
    for row in rows:
        key = resultkey(row, dataset)
        if key in found and found[key] != row and key.startswith("local-"):
            key += (
                "-"
                + hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[
                    :8
                ]
            )
        if key not in found:
            found[key] = row
        elif found[key] != row:
            conflicts.append(key)
    return [{"key": k, "evaluation": v} for k, v in found.items()], conflicts
