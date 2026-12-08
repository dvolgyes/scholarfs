"""The directory of one page of a relationship list."""

from functools import partial

from scholarfs.graph.spot import Spot
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.leaves import leaves
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.seek import seek


def chapter(mount: Mount, spot: Spot) -> Folder:
    """Return ``@page/NNNN/``: a listing may request the page, a lookup does not."""
    return Folder(partial(leaves, mount, spot), find=partial(seek, mount, spot))
