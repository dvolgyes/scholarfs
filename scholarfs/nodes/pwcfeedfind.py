"""The lookup of one entry of a PwC feed."""

from collections.abc import Callable, Mapping

from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.pwcpick import pwcpick


def pwcfeedfind(
    pages: Folder, entries: Callable[[], Mapping[str, Child]], name: str
) -> Child | None:
    """Return ``@page/`` without a request, or an entry of the first page."""
    return pages if name == "@page" else pwcpick(entries, name)
