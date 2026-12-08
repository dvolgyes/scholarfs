"""The check of an S2 paper found for a PwC record."""

from scholarfs.pwc.matches import Matches, Row
from scholarfs.pwc.verdict import verdict
from scholarfs.refs.arxiv import arxiv
from scholarfs.store.known import known
from scholarfs.store.layout import Layout


def agree(matches: Matches, layout: Layout, key: str, found: str, base: str) -> Row:
    """Return the verdict on the S2 paper ``found`` for the PwC record ``key``.

    S2 must report the arXiv ID ``base``, and no other PwC record may
    hold the S2 paper.

    Args:
        matches: The match index.
        layout: The library paths, for the S2 stub.
        key: The PwC catalog ID.
        found: The S2 paper ID.
        base: The arXiv ID of the PwC record.

    Returns:
        The state and evidence.
    """
    ids = (known(layout, found) or {}).get("externalIds") or {}
    theirs = arxiv(ids.get("ArXiv"))
    if theirs != base:
        return verdict(
            "conflict", f"ARXIV:{base} gives S2 {found}, whose arXiv ID is {theirs}"
        )
    rival = matches.s2(found)
    if rival and rival["state"] == "matched" and rival["pwc"] not in {None, key}:
        return verdict("conflict", f"S2 {found} is matched to PwC {rival['pwc']}")
    return verdict(
        "matched", f"ARXIV:{base} gives S2 {found}", f"S2 reports arXiv ID {theirs}"
    )
