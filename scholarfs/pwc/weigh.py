"""The check of a PwC record found for an S2 paper."""

from typing import Any

from scholarfs.pwc.matches import Matches, Row
from scholarfs.pwc.patterns import PWC_ID
from scholarfs.pwc.verdict import verdict
from scholarfs.refs.arxiv import arxiv


def weigh(matches: Matches, key: str, record: dict[str, Any], base: str) -> Row:
    """Return the verdict on ``record`` for the S2 paper ``key``.

    The record must be in the catalog, carry the arXiv ID ``base`` and
    belong to no other S2 paper. Only a match names the PwC record; a
    rejected one is the ``candidate``.

    Args:
        matches: The match index.
        key: The S2 paper ID.
        record: The ``get_paper_info`` answer for ``base``.
        base: The arXiv ID of the S2 paper.

    Returns:
        The state, the evidence, any ``candidate`` and, on a match, ``pwc``.
    """
    paper = record.get("paper") or {}
    found = str(paper.get("id"))
    if record.get("in_catalog") is not True or not PWC_ID.fullmatch(found):
        return verdict("no_match", f"{base} has public metadata only")
    theirs = arxiv(paper.get("arxiv_id"))
    if theirs != base:
        reason = f"{base} gives PwC {found}, whose arXiv ID is {theirs}"
        return {"candidate": found} | verdict("conflict", reason)
    rival = matches.pwc(found)
    if rival and rival["state"] == "matched" and rival["s2"] != key:
        reason = f"PwC {found} is matched to S2 {rival['s2']}"
        return {"candidate": found} | verdict("conflict", reason)
    evidence = (
        f"S2 arXiv ID {base} gives PwC {found}",
        f"PwC reports arXiv ID {theirs}",
    )
    return {"pwc": found, "candidate": found} | verdict("matched", *evidence)
