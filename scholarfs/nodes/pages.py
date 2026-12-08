"""The ``@page/`` directory of a relationship list (D11)."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.paged import paged
from scholarfs.nodes.turn import turn


def pages(mount: Mount, key: str, view: str) -> Folder:
    """Return ``@page/``: it lists the saved pages and finds any page by number."""
    return Folder(
        partial(paged, mount, key, view), find=partial(turn, mount, key, view)
    )
