"""The cached Hub Markdown rendition of a paper."""

from functools import partial

from scholarfs.hf.encoded import encoded
from scholarfs.hf.page import page
from scholarfs.nodes.hfrecord import HOST
from scholarfs.nodes.hubbed import hubbed
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.snap import snap
from scholarfs.pwc.snapshot import Snapshot


def hfpage(mount: Mount, base: str) -> Snapshot:
    """Return the ``/papers/<base>.md`` rendition and its class; one request when not cached.

    Args:
        mount: The mount.
        base: An arXiv ID without a version.

    Returns:
        The snapshot.
    """
    hub = hubbed(mount)
    key = encoded(base)
    where = f"/{HOST}/papers/{key}/hf-{key}-paper-page.md"
    fetch = partial(page, hub.api, base)
    return snap(
        mount,
        hub.paper(base) / "page.json",
        fetch,
        where=where,
        ttl=mount.settings.cache.detail_cache_ttl,
        host=HOST,
    )
