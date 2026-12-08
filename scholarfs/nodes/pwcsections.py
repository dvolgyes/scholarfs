"""The entries of the ``paperswithcode.co/`` root."""

from functools import partial

from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcpapers import pwcpapers
from scholarfs.nodes.pwctaxonomy import pwctaxonomy
from scholarfs.nodes.pwctrending import pwctrending


def pwcsections(mount: Mount) -> dict[str, Child]:
    """Return ``papers/``, ``tasks/``, ``methods/`` and their trending directories."""
    found: dict[str, Child] = {"papers": pwcpapers(mount)}
    for kind in ("tasks", "methods"):
        found[kind] = pwctaxonomy(mount, kind)
        found[f"trending-{kind}"] = Folder(partial(pwctrending, mount, kind))
    return found
