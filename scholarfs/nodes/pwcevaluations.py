"""The cached evaluations of a PwC paper."""

from functools import partial

from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.snap import snap
from scholarfs.pwc.pages import pages
from scholarfs.pwc.snapshot import Snapshot


def pwcevaluations(mount: Mount, key: str) -> Snapshot:
    """Return every page of ``get_paper_evaluations`` for ``key``, cached."""
    own = equipped(mount)
    fetch = partial(
        pages, own.pwc, "get_paper_evaluations", {"paper": key}, "evaluations"
    )
    path = own.places.paper(key) / "evaluations.json"
    return snap(
        mount,
        path,
        fetch,
        where=f"/paperswithcode.co/papers/{key}",
        ttl=mount.settings.cache.detail_cache_ttl,
    )
