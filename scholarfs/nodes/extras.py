"""The fixed entries of a relationship directory."""

from functools import partial

from scholarfs.graph.report import report
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.folder import Child
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pages import pages


def extras(mount: Mount, key: str, view: str) -> dict[str, Child]:
    """Return ``@page/`` and ``status.json``, which is computed at each open."""
    status = Blob(make=partial(report, mount.layout, key, view))
    return {"@page": pages(mount, key, view), "status.json": status}
