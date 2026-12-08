"""The cached Hub paper verdict of an arXiv ID."""

from functools import partial

from scholarfs.hf.encoded import encoded
from scholarfs.hf.paper import paper
from scholarfs.nodes.hubbed import hubbed
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.snap import snap
from scholarfs.pwc.snapshot import Snapshot

HOST = "huggingface.co"


def hfrecord(mount: Mount, base: str) -> Snapshot:
    """Return the Hub verdict on the arXiv ID ``base``; one request when not cached.

    Args:
        mount: The mount.
        base: An arXiv ID without a version.

    Returns:
        The snapshot of the verdict; a missing paper is a verdict too.
    """
    hub = hubbed(mount)
    where = f"/{HOST}/papers/{encoded(base)}"
    fetch = partial(paper, hub.api, base)
    return snap(
        mount,
        hub.paper(base) / "paper.json",
        fetch,
        where=where,
        ttl=mount.settings.cache.detail_cache_ttl,
        host=HOST,
    )
