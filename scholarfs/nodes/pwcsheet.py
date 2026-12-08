"""The cached page of a PwC paper feed, valid for ``list_cache_ttl`` within its UTC date."""

from functools import partial

from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.snap import snap
from scholarfs.pwc.arguments import arguments
from scholarfs.pwc.midnight import midnight
from scholarfs.pwc.sheet import sheet
from scholarfs.pwc.snapshot import Snapshot


def pwcsheet(
    mount: Mount, kind: str, slug: str | None, name: str, number: int
) -> Snapshot:
    """Return page ``number`` of feed ``name``; built again when old or on a later UTC date.

    Args:
        mount: The mount.
        kind: ``tasks`` or ``methods``.
        slug: The named entity; ``None`` for the root feed.
        name: The feed name.
        number: The filesystem page, from 1.

    Returns:
        The snapshot; a failed rebuild keeps the old one, stale.
    """
    own, now = equipped(mount), mount.store.clock()
    filters = arguments(kind, slug, name, now.date())
    fetch = partial(sheet, own.pwc, filters, number, clock=mount.store.clock)
    scope = kind if slug is None else f"{kind}/{slug}"
    where = f"/paperswithcode.co/{scope}/{name}"
    path = own.places.feed(kind, slug, name, number)
    ttl = min(midnight(now), mount.settings.cache.list_cache_ttl)
    return snap(mount, path, fetch, where=where, ttl=ttl)
