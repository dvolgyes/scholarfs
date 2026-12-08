"""The entries of a completed search, by ID."""

import re

from scholarfs.names.entry import S2_ID, entry
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.folder import Child
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.paper import paper
from scholarfs.search.note import note
from scholarfs.search.snapshot import Snapshot

AUTHOR_ID = re.compile(r"[0-9]{1,20}")


def hits(mount: Mount, snap: Snapshot) -> dict[str, tuple[str, Child]]:
    """Return the display name and node of each hit, keyed by the ID that lookup reads.

    Paper hits are entry directories, author hits are links to
    ``authors/<id>``, and snippet hits are ``0001.md`` and so on. A hit
    without a well-formed ID is left out.

    Args:
        mount: The mount.
        snap: A completed search.

    Returns:
        ``{id: (name, node)}`` in provider order.
    """
    state = mount.store.state
    found: dict[str, tuple[str, Child]] = {}
    for rank, hit in enumerate(snap.hits, 1):
        match snap.query.root:
            case "search" | "search-title" if S2_ID.fullmatch(str(hit.get("paperId"))):
                key = state.canonical(hit["paperId"])
                found[key] = (
                    entry(key, hit.get("title")),
                    paper(mount, key, entry=True),
                )
            case "search-author" if AUTHOR_ID.fullmatch(str(hit.get("authorId"))):
                key = hit["authorId"]
                target = Link(f"{mount.point}/authors/{key}")
                found[key] = (entry(key, hit.get("name")), target)
            case "search-snippet":
                key = f"{rank:04d}.md"
                paper_id = str(hit.get("paperId"))
                link = (
                    f"{mount.point}/papers/{paper_id}"
                    if S2_ID.fullmatch(paper_id)
                    else None
                )
                found[key] = (key, Blob(note(hit, link).encode()))
    return found
