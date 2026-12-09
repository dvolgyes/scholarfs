"""An estimate of the memory that a kept paper directory holds."""

from scholarfs.nodes.footprint import footprint
from scholarfs.nodes.kept import Kept
from scholarfs.nodes.payload import payload

BASE = 256
ENTRY = 128


def weight(kept: Kept) -> int:
    """Return the estimated bytes of ``kept``: its paths, its entries and their content.

    ``BASE`` and ``ENTRY`` stand for the Python objects of a directory and
    of an entry. ``tracemalloc`` measurements of real paper directories on
    Python 3.12 to 3.14 set them and the costs of ``footprint``, so that the
    estimate is not below the memory on any of these versions. Objects cost
    most on 3.14, so the estimate exceeds the memory on 3.12 and 3.13 up to
    about twice, and the memo keeps fewer directories there.
    """
    paths = sum(footprint(p) for p in kept.paths)
    entries = sum(ENTRY + len(n) + payload(c) for n, c in kept.entries.items())
    return BASE + paths + entries
