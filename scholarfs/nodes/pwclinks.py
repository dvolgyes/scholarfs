"""A directory of links to PwC papers, named by entry."""

from collections.abc import Iterable
from typing import Any

from scholarfs.names.entry import entry
from scholarfs.nodes.folder import Child
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount
from scholarfs.pwc.patterns import PWC_ID


def pwclinks(mount: Mount, rows: Iterable[dict[str, Any]]) -> dict[str, Child]:
    """Return ``<id> - <title>`` links to ``/paperswithcode.co/papers/<id>``.

    A row without a well-formed catalog ID is left out.
    """
    return {
        entry(str(row["id"]), row.get("title")): Link(
            f"{mount.point}/paperswithcode.co/papers/{row['id']}"
        )
        for row in rows
        if PWC_ID.fullmatch(str(row.get("id")))
    }
