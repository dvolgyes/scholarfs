"""The remote-only PDF that a paper directory lists (O1)."""

from collections.abc import Mapping
from typing import Any

from scholarfs.nodes.mount import Mount
from scholarfs.nodes.remote import Remote
from scholarfs.pdf.source import source
from scholarfs.settings.net import PdfFetch
from scholarfs.state.label import Label
from scholarfs.store.manifest import manifest


def fetchable(mount: Mount, key: str, record: Mapping[str, Any]) -> Remote | None:
    """Return the remote-only PDF of ``key``; ``None`` when ``pdf_fetch`` lists none.

    ``never`` lists none, and ``positive`` lists it only for a paper that is
    positive in some collection. A URL that answered 404 or 410 is not
    listed; a new URL in the record is.

    Args:
        mount: The mount.
        key: The canonical paper ID; its PDF is not local.
        record: Its S2 record.

    Returns:
        The node, or ``None``.
    """
    policy = mount.settings.net.pdf_fetch
    found = source(record)
    if found is None or policy is PdfFetch.NEVER:
        return None
    if policy is PdfFetch.POSITIVE and not any(
        c.papers.get(key) is Label.POSITIVE
        for c in mount.store.state.collections.values()
    ):
        return None
    origin, url = found
    last = manifest(mount.layout, key)["assets"].get(f"{key}.pdf") or {}
    if last.get("state") == "unavailable" and last.get("source") == url:
        return None
    return Remote(key, origin, url, f"/papers/{key}/{key}.pdf")
