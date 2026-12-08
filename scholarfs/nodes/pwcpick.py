"""The lookup of one entry of a ranked PwC directory."""

from collections.abc import Callable, Mapping

from scholarfs.nodes.folder import Child
from scholarfs.pwc.rankname import rankname


def pwcpick(entries: Callable[[], Mapping[str, Child]], name: str) -> Child | None:
    """Return the entry ``name``; a ranked entry resolves by its catalog ID alone.

    A path that keeps an old rank or title therefore reaches the paper
    while it is listed.
    """
    found = entries()
    if name in found or (key := rankname(name)) is None:
        return found.get(name)
    return next(
        (child for shown, child in found.items() if rankname(shown) == key), None
    )
