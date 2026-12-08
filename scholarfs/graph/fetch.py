"""The request of one page of a relationship list."""

from errno import ENOENT

from scholarfs.disk.dump import dump
from scholarfs.disk.replace import replace
from scholarfs.errors import FsError
from scholarfs.graph.linked import linked
from scholarfs.graph.sheet import Sheet
from scholarfs.graph.spot import Spot
from scholarfs.graph.views import ENDPOINTS, SIDES
from scholarfs.nodes.mount import Mount
from scholarfs.s2.edges import edges
from scholarfs.stamp import stamp
from scholarfs.store.keep import keep


def fetch(mount: Mount, spot: Spot, *, urgent: bool) -> Sheet:
    """Request page ``spot`` from S2 and save it; each named paper gets a stub.

    Page ``n`` starts at edge ``(n - 1) * page_size``, so it costs one
    request and no walk through the pages before it.

    Args:
        mount: The mount.
        spot: The page.
        urgent: Whether a filesystem callback waits.

    Returns:
        The saved page.

    Raises:
        FsError: ``ENOENT`` when S2 does not know the paper; the errno of a
            failed request.
    """
    size = mount.settings.limits.page_size
    offset = (spot.number - 1) * size
    api = mount.resolver.api
    found = edges(
        api, spot.key, ENDPOINTS[spot.view], offset=offset, limit=size, urgent=urgent
    )
    if found is None:
        raise FsError(ENOENT, f"S2 does not know {spot.key}")
    at = stamp(mount.store.clock())
    sheet = Sheet(offset, size, at, found.items, found.next, found.total)
    keep(mount.layout, linked(sheet, SIDES[spot.view]))
    replace(spot.path(mount.layout), dump(sheet.row()))
    return sheet
