"""The directory of one leaderboard result."""

from functools import partial
from typing import Any

from scholarfs.disk.dump import dump
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwccode import pwccode
from scholarfs.pwc.patterns import PWC_ID


def pwcresult(mount: Mount, row: dict[str, Any], placed: dict[str, Any]) -> Folder:
    """Return ``result.json``, the ``paper`` link and ``code.md`` of one evaluation.

    Args:
        mount: The mount.
        row: The evaluation as the provider returned it.
        placed: The key, scope, metric, rank or reason of the row on this board.

    Returns:
        The directory; ``paper`` is left out without a catalog paper ID.
    """
    found: dict[str, Child] = {
        "result.json": Blob(dump(placed | {"evaluation": row})),
        "code.md": Blob(make=partial(pwccode, mount, row)),
    }
    paper = str(row.get("paper_id"))
    if PWC_ID.fullmatch(paper):
        found["paper"] = Link(f"{mount.point}/paperswithcode.co/papers/{paper}")
    return Folder(lambda: found)
