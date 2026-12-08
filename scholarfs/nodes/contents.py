"""The entries of a paper directory (D3)."""

from functools import partial

from scholarfs.disk.isdir import isdir
from scholarfs.graph.views import ENDPOINTS
from scholarfs.nodes.files import files
from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.hftwin import hftwin
from scholarfs.nodes.link import Link
from scholarfs.nodes.listing import listing
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.relation import relation
from scholarfs.nodes.s2arxiv import s2arxiv
from scholarfs.nodes.staging import staging
from scholarfs.nodes.twin import twin
from scholarfs.store.staged import staged

GRAPH = ("references", "cited-by", "authors")
SHELVES = ("versions", "source")


def contents(mount: Mount, key: str, *, entry: bool) -> dict[str, Child]:
    """Return the entries of the canonical directory of ``key``, or of an entry.

    Files, scratch files and ``attachments/`` are the same in both. In an
    entry directory, the relationship directories, ``versions`` and
    ``source`` are links to the canonical ones. A matched paper has a
    ``paperswithcode`` or ``huggingface`` link.

    Args:
        mount: The mount.
        key: The canonical paper ID.
        entry: Whether the directory is an entry in a list view.

    Returns:
        The entries by name.
    """
    home = f"/papers/{key}"
    base = mount.layout.papers / key
    found: dict[str, Child] = staging(staged(mount.layout, base), home) | files(
        mount, key
    )
    notes = base / "attachments"
    stage = staged(mount.layout, notes)
    rows = partial(listing, notes, f"{home}/attachments", writable=True, stage=stage)
    found["attachments"] = Folder(rows, writable=True, disk=notes)
    shelves = [name for name in SHELVES if isdir(base / name)]
    for name in (*GRAPH, *shelves):
        if entry:
            found[name] = Link(f"{mount.point}{home}/{name}")
        elif name in ENDPOINTS:
            found[name] = relation(mount, key, name)
        elif name in GRAPH:
            found[name] = Folder()
        else:
            found[name] = Folder(
                partial(listing, base / name, f"{home}/{name}", writable=False)
            )
    return found | twin(mount, key) | hftwin(mount, s2arxiv(mount, key))
