"""The cached first listing of PwC tasks or methods."""

from functools import partial
from typing import Any

from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.snap import snap
from scholarfs.pwc.snapshot import Snapshot


def pwcfirst(mount: Mount, kind: str, tool: str, filters: dict[str, Any]) -> Snapshot:
    """Return the answer of one ``tool`` call, cached for ``list_cache_ttl``."""
    own = equipped(mount)
    fetch = partial(own.pwc.call, tool, filters)
    where = f"/paperswithcode.co/{kind}/index.tsv"
    return snap(
        mount,
        own.places.index(kind),
        fetch,
        where=where,
        ttl=mount.settings.cache.list_cache_ttl,
    )
