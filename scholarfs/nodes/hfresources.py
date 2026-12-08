"""The ``hf-<arxiv id>-<kind>.json`` content."""

from functools import partial

from scholarfs.disk.dump import dump
from scholarfs.errors import FsError
from scholarfs.hf.encoded import encoded
from scholarfs.hf.inventory import inventory
from scholarfs.hf.resources import resources
from scholarfs.nodes.hfrecord import HOST, hfrecord
from scholarfs.nodes.hubbed import hubbed
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.snap import snap
from scholarfs.pwc.snapshot import Snapshot
from scholarfs.pwc.staleness import staleness


def hfresources(mount: Mount, base: str, kind: str) -> bytes:
    """Return the ``kind`` resources of a Hub paper; the listing is fetched at open.

    A failed listing leaves the embedded resources, marked partial with
    the failure.

    Args:
        mount: The mount.
        base: An arXiv ID without a version.
        kind: ``models``, ``datasets`` or ``spaces``.

    Returns:
        The JSON text.
    """
    hub, key = hubbed(mount), encoded(base)
    record = hfrecord(mount, base).data.get("paper") or {}
    where = f"/{HOST}/papers/{key}/hf-{key}-{kind}.json"
    fetch = partial(inventory, hub.api, base, kind)
    listing: Snapshot | None = None
    try:
        listing = snap(
            mount,
            hub.paper(base) / f"{kind}.json",
            fetch,
            where=where,
            ttl=mount.settings.cache.list_cache_ttl,
            host=HOST,
        )
    except FsError as exc:
        problems = [{"errno": exc.code, "reason": exc.message}]
    else:
        problems = [stale] if (stale := staleness(listing)) else []
    body = resources(record, kind, None if listing is None else listing.data, problems)
    return dump(
        body
        | {
            "fetched": None if listing is None else listing.fetched,
            "source": f"https://huggingface.co/api/{kind}?filter=arxiv:{base}",
        }
    )
