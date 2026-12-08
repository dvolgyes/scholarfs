"""The match of a PwC record to its S2 paper, starting from PwC."""

from typing import Any

from scholarfs.pwc.matches import Matches, Row
from scholarfs.pwc.seek import seek
from scholarfs.refs.arxiv import arxiv
from scholarfs.refs.resolver import Resolver


def pair(
    matches: Matches, resolver: Resolver, record: dict[str, Any], *, at: str
) -> Row:
    """Return the match row of ``record``, a ``get_paper_info`` answer.

    A settled row costs nothing; an unsettled one costs at most one S2
    lookup.

    Args:
        matches: The match index.
        resolver: The S2 resolver.
        record: The PwC answer.
        at: The check time.

    Returns:
        The saved row.
    """
    paper = record["paper"]
    key = str(paper["id"])
    old = matches.pwc(key)
    if old and old["state"] != "pending":
        return old
    base = arxiv(paper.get("arxiv_id"))
    row: Row = {"pwc": key, "s2": None, "arxiv": base, "checked": at}
    return matches.put(row | seek(matches, resolver, record, base))
