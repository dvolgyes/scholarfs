"""The adoption of the direct edits of every paper directory at mount."""

from errno import EIO

from loguru import logger

from scholarfs.adopt.paper import paper
from scholarfs.names.entry import S2_ID
from scholarfs.nodes.mount import Mount
from scholarfs.stamp import stamp


def library(mount: Mount) -> None:
    """Adopt the direct edits in each paper directory under ``data/papers/``.

    Run before the background work starts. A directory that cannot be read
    is an I/O error in the journal; the labels never change.

    Args:
        mount: The mount.
    """
    layout, at = mount.layout, stamp(mount.store.clock())
    try:
        keys = sorted(
            p.name for p in layout.papers.iterdir() if S2_ID.fullmatch(p.name)
        )
    except FileNotFoundError:
        return
    except OSError as exc:
        mount.journal.add("/papers", EIO, f"the paper directories: {exc.strerror}")
        return
    for key in keys:
        try:
            changed = paper(layout, key, at)
        except OSError as exc:
            mount.journal.add(f"/papers/{key}", EIO, f"not adopted: {exc.strerror}")
            continue
        if changed:
            logger.info("adopted the direct edits of {}: {}", key, ", ".join(changed))
