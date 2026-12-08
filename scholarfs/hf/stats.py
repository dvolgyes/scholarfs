"""The ``hf-<arxiv id>-stats.json`` content of a Hub paper."""

from typing import Any

from scholarfs.hf.kinds import KINDS
from scholarfs.hf.linked import linked

NOTE = "Hub counts; they do not affect leaderboard ranks or collection labels"


def stats(record: dict[str, Any], fetched: str) -> dict[str, Any]:
    """Return the upvotes, stars and resource totals of a record, with its fetch time.

    Args:
        record: The verified Hub paper record.
        fetched: When it arrived.

    Returns:
        The counts.
    """
    return {
        "provider": "huggingface.co",
        "arxiv": record.get("id"),
        "fetched": fetched,
        "upvotes": record.get("upvotes"),
        "github_stars": record.get("githubStars"),
        "reported_totals": {
            kind: record.get(total) for kind, (_, _, total, _) in KINDS.items()
        },
        "embedded": {kind: len(linked(record, kind)) for kind in KINDS},
        "note": NOTE,
    }
