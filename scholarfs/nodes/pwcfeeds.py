"""The seven paper feeds of a PwC taxonomy directory."""

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcfeed import pwcfeed
from scholarfs.pwc.feeds import FEEDS


def pwcfeeds(mount: Mount, kind: str, slug: str | None) -> dict[str, Folder]:
    """Return the feeds of the entity ``slug``, or of the root of ``kind``.

    None of them sends a request until it is listed.
    """
    return {name: pwcfeed(mount, kind, slug, name) for name in FEEDS}
