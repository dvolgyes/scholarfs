"""The files and directories that the entries of a paper directory are built from."""

from pathlib import Path

from scholarfs.graph.views import REFERENCES
from scholarfs.nodes.hubfile import hubfile
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.s2arxiv import s2arxiv
from scholarfs.store.staged import staged


def inputs(mount: Mount, key: str) -> tuple[Path, ...]:
    """Return the paths whose change can change the entries of ``key``.

    The paper directory holds its files, the manifest and the shelves; the
    staging directory holds its scratch files; the stub gives the snapshots
    and the arXiv ID; the reference pages give the bibliography; the match
    index and the Hub verdict give the twin links.
    """
    base = mount.layout.papers / key
    found = [
        base,
        staged(mount.layout, base),
        mount.layout.stub(key),
        mount.layout.edges(key, REFERENCES),
    ]
    if mount.providers is not None:
        found.append(mount.providers.matches.path)
    if (hub := hubfile(mount, s2arxiv(mount, key))) is not None:
        found.append(hub)
    return tuple(found)
