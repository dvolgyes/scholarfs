"""The first page of a PwC feed with its ``@page/``."""

from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcfeedpage import pwcfeedpage


def pwcfront(
    mount: Mount, kind: str, slug: str | None, name: str, pages: Folder
) -> dict[str, Child]:
    """Return the entries of page 1 and ``@page/``."""
    return pwcfeedpage(mount, kind, slug, name, 1) | {"@page": pages}
