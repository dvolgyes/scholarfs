"""The cached record of a PwC task or method."""

from functools import partial

from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.snap import snap
from scholarfs.pwc.feeds import KINDS
from scholarfs.pwc.snapshot import Snapshot


def pwcentity(mount: Mount, kind: str, slug: str) -> Snapshot:
    """Return the record of ``slug`` from ``get_task`` or ``get_method``.

    The tool also takes a name, an ID or a synonym, so the record can
    carry another slug. A slug the catalog lacks fails with ``ENOENT``.

    Args:
        mount: The mount.
        kind: ``tasks`` or ``methods``.
        slug: The requested slug.

    Returns:
        The snapshot.
    """
    own, single = equipped(mount), KINDS[kind]
    fetch = partial(own.pwc.call, f"get_{single}", {single: slug})
    path = own.places.entity(kind, slug) / "record.json"
    return snap(
        mount,
        path,
        fetch,
        where=f"/paperswithcode.co/{kind}/{slug}",
        ttl=mount.settings.cache.detail_cache_ttl,
    )
