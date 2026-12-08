"""An estimate of the memory that a kept paper directory holds."""

from scholarfs.nodes.blob import Blob
from scholarfs.nodes.disk import Disk
from scholarfs.nodes.kept import Kept
from scholarfs.nodes.link import Link
from scholarfs.nodes.remote import Remote

BASE = 1280
ENTRY = 512


def weight(kept: Kept) -> int:
    """Return the estimated bytes of ``kept``: its text and content, and a fixed overhead.

    ``BASE`` and ``ENTRY`` stand for the Python objects around the text;
    ``tracemalloc`` measurements of real paper directories set them.
    """
    total = BASE + sum(len(str(p)) for p in kept.paths)
    for name, node in kept.entries.items():
        total += ENTRY + len(name)
        match node:
            case Blob(data=data, home=home):
                total += len(data) + len(home or "")
            case Disk(path=path, home=home):
                total += len(str(path)) + len(home)
            case Link(target=target):
                total += len(target)
            case Remote(sources=sources, home=home):
                total += len(home) + sum(len(url) for _, url in sources)
    return total
