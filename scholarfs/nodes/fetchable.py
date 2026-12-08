"""Whether a paper directory may list its remote-only PDF (O1)."""

from scholarfs.nodes.mount import Mount
from scholarfs.settings.net import PdfFetch
from scholarfs.state.label import Label


def fetchable(mount: Mount, key: str) -> bool:
    """Return whether ``pdf_fetch`` lets the remote-only PDF of ``key`` be listed.

    ``never`` lists none, and ``positive`` lists it only for a paper that is
    positive in some collection.
    """
    match mount.settings.net.pdf_fetch:
        case PdfFetch.NEVER:
            return False
        case PdfFetch.POSITIVE:
            return any(
                c.papers.get(key) is Label.POSITIVE
                for c in mount.store.state.collections.values()
            )
    return True
