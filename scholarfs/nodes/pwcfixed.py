"""The lookup of an entry of ``tasks/`` or ``methods/``."""

from scholarfs.nodes.folder import Child
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcnamed import pwcnamed
from scholarfs.nodes.pwcroster import pwcroster


def pwcfixed(mount: Mount, kind: str, name: str) -> Child | None:
    """Return a feed, ``index.tsv`` or a resolved entity.

    The catalog answers for any other name.
    """
    found = pwcroster(mount, kind).get(name)
    return pwcnamed(mount, kind, name) if found is None else found
