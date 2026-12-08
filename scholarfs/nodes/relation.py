"""A relationship directory: ``references/`` or ``cited-by/`` (D11)."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.listed import listed
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.named import named


def relation(mount: Mount, key: str, view: str) -> Folder:
    """Return the links of page 1 of ``view`` of ``key``, with the paging entries.

    Listing it sends at most the request of page 1; a lookup sends none.
    """
    return Folder(
        partial(listed, mount, key, view), find=partial(named, mount, key, view)
    )
