"""The lineage and related papers of a PwC paper."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcanswer import pwcanswer
from scholarfs.nodes.pwcrows import pwcrows

RELATED = 20
SIDES = ("predecessors", "successors")


def pwcnear(mount: Mount, key: str) -> dict[str, Folder]:
    """Return ``lineage/`` and ``related/``; each sends one request when listed first."""
    lineage = partial(
        pwcanswer, mount, key, "lineage", "get_paper_lineage", {"paper": key}
    )
    related = partial(
        pwcanswer,
        mount,
        key,
        "related",
        "get_related_papers",
        {"paper": key, "limit": RELATED},
    )
    sides = {side: Folder(partial(pwcrows, mount, lineage, side)) for side in SIDES}
    return {
        "lineage": Folder(lambda: sides),
        "related": Folder(partial(pwcrows, mount, related, "items")),
    }
