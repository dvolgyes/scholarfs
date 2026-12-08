"""The cached ``get_paper_info`` record of a PwC paper."""

from functools import partial

from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.snap import snap
from scholarfs.pwc.fetch import fetch
from scholarfs.pwc.snapshot import Snapshot


def pwcrecord(mount: Mount, key: str) -> Snapshot:
    """Return the record of the PwC paper ``key``; one request when not cached.

    A paper that the catalog lacks fails with ``ENOENT``; a failed request
    fails with its errno when nothing is saved.

    Args:
        mount: The mount.
        key: The PwC catalog ID.

    Returns:
        The snapshot of ``get_paper_info``.
    """
    own = equipped(mount)
    path = own.places.paper(key) / "record.json"
    where = f"/paperswithcode.co/papers/{key}"
    return snap(
        mount,
        path,
        partial(fetch, own.pwc, key),
        where=where,
        ttl=mount.settings.cache.detail_cache_ttl,
    )
