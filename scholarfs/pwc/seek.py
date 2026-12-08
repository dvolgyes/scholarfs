"""The S2 side of a PwC record."""

from typing import Any

from scholarfs.errors import FsError
from scholarfs.pwc.agree import agree
from scholarfs.pwc.matches import Matches, Row
from scholarfs.pwc.verdict import verdict
from scholarfs.refs.resolver import Resolver


def seek(
    matches: Matches, resolver: Resolver, record: dict[str, Any], base: str | None
) -> Row:
    """Return the verdict on ``record`` and the S2 paper that its arXiv ID gives.

    Only an in-catalog record with an arXiv ID costs an S2 lookup; a
    failed lookup is ``pending``.

    Args:
        matches: The match index.
        resolver: The S2 resolver.
        record: The ``get_paper_info`` answer.
        base: Its arXiv ID.

    Returns:
        The state, the evidence and any ``s2`` ID.
    """
    if record.get("in_catalog") is not True:
        return verdict("no_match", "not in the catalog")
    if base is None:
        return verdict("no_match", "no arXiv ID")
    try:
        found = resolver.find(f"ARXIV:{base}")
    except FsError as exc:
        return verdict("pending", exc.message)
    if found is None:
        return verdict("no_match", f"S2 lacks ARXIV:{base}")
    key = str(record["paper"]["id"])
    return {"s2": found} | agree(matches, resolver.layout, key, found, base)
