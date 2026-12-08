"""The ``tasks/`` or ``methods/`` directory of Papers with Code."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcfixed import pwcfixed
from scholarfs.nodes.pwcroster import pwcroster


def pwctaxonomy(mount: Mount, kind: str) -> Folder:
    """Return ``kind``: it lists what is resolved and finds any slug by name."""
    return Folder(partial(pwcroster, mount, kind), find=partial(pwcfixed, mount, kind))
