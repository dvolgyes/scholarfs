"""One page of a relationship list, from the saved snapshot or from S2."""

from datetime import datetime, timedelta

from scholarfs.disk.exists import exists
from scholarfs.errors import FsError
from scholarfs.graph.cite import cite
from scholarfs.graph.fetch import fetch
from scholarfs.graph.sheet import Sheet
from scholarfs.graph.spot import Spot
from scholarfs.graph.views import REFERENCES
from scholarfs.nodes.mount import Mount


def page(mount: Mount, spot: Spot, *, urgent: bool = True) -> Sheet:
    """Return page ``spot``; request it only when it is not saved or is old.

    A saved page is fresh for ``graph_ttl`` and while the page size stays
    the same. A failed refresh keeps the saved page and adds a log line.
    Concurrent callers share one request. A new page of references
    updates a stored ``<id>-references.bib``.

    Args:
        mount: The mount.
        spot: The page.
        urgent: Whether a filesystem callback waits.

    Returns:
        The page.

    Raises:
        FsError: The errno of a failed request, when no page is saved.
    """
    limits = mount.settings.limits
    with mount.locks[spot.home]:
        saved = Sheet.load(spot.path(mount.layout))
        if saved is not None and saved.size == limits.page_size:
            age = mount.store.clock() - datetime.fromisoformat(saved.fetched_at)
            if age < timedelta(seconds=limits.graph_ttl):
                return saved
        try:
            sheet = fetch(mount, spot, urgent=urgent)
        except FsError as exc:
            if saved is None:
                raise
            mount.journal.add(
                spot.home, exc.code, f"kept the saved page: {exc.message}"
            )
            return saved
    bib = mount.layout.file(spot.key, "-references.bib")
    if spot.view == REFERENCES and exists(bib):
        with mount.locks[spot.key]:
            cite(mount.layout, spot.key, sheet.fetched_at)
    return sheet
