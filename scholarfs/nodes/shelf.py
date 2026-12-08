"""One entry of ``collections/``."""

from scholarfs.nodes.folder import Child
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.sidecar import sidecar
from scholarfs.nodes.view import view
from scholarfs.state.view import View


def shelf(mount: Mount, name: str) -> Child | None:
    """Return the view or sibling file ``name``, or ``None`` when absent."""
    found = View.find(name, mount.store.state)
    return view(mount, found) if found else sidecar(mount, name)
