"""The match of an S2 paper to its PwC record, starting from S2."""

from collections.abc import Callable
from errno import ENOENT
from typing import Any

from scholarfs.errors import FsError
from scholarfs.pwc.matches import Matches, Row
from scholarfs.pwc.verdict import verdict
from scholarfs.pwc.weigh import weigh
from scholarfs.refs.arxiv import arxiv


def claim(
    matches: Matches,
    key: str,
    ids: dict[str, Any],
    lookup: Callable[[str], dict[str, Any]],
    *,
    at: str,
) -> Row:
    """Return the match row of the S2 paper ``key``.

    The index answers first. On a miss the S2 arXiv ID costs one PwC
    request. Until a match, the row names no PwC record, so it never
    replaces the row of one. A failed request leaves the row pending and
    raises.

    Args:
        matches: The match index.
        key: The S2 paper ID.
        ids: Its S2 ``externalIds``.
        lookup: Returns, and caches, the PwC record of an arXiv ID.
        at: The check time.

    Returns:
        The saved row.

    Raises:
        FsError: The failure of the PwC request.
    """
    old = matches.s2(key)
    if old and old["state"] != "pending":
        return old
    base = arxiv(ids.get("ArXiv"))
    row: Row = {"pwc": None, "s2": key, "arxiv": base, "checked": at}
    if base is None:
        return matches.put(row | verdict("no_match", "no arXiv ID in S2"))
    try:
        record = lookup(base)
    except FsError as exc:
        if exc.code == ENOENT:
            return matches.put(row | verdict("no_match", f"PwC lacks {base}"))
        matches.put(row | verdict("pending", exc.message))
        raise
    return matches.put(row | weigh(matches, key, record, base))
