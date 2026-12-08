"""A PwC paper feed: its first page and ``@page/``."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcfront import pwcfront
from scholarfs.nodes.pwcfeedfind import pwcfeedfind
from scholarfs.nodes.pwcturn import pwcturn
from scholarfs.nodes.pwcturned import pwcturned


def pwcfeed(mount: Mount, kind: str, slug: str | None, name: str) -> Folder:
    """Return feed ``name`` of the entity ``slug``, or of the root of ``kind``.

    It lists ranks 1 to 100; ``@page/`` holds the later pages.
    """
    pages = Folder(
        partial(pwcturned, mount, kind, slug, name),
        find=partial(pwcturn, mount, kind, slug, name),
    )
    entries = partial(pwcfront, mount, kind, slug, name, pages)
    return Folder(entries, find=partial(pwcfeedfind, pages, entries))
