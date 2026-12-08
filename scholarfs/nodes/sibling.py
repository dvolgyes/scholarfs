"""The lookup of one name in an S2 paper directory."""

from functools import partial

from scholarfs.nodes.contents import contents
from scholarfs.nodes.folder import Child
from scholarfs.nodes.hfclaim import hfclaim
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcarxiv import pwcarxiv
from scholarfs.nodes.s2arxiv import s2arxiv
from scholarfs.nodes.twin import twin
from scholarfs.pwc.claim import claim
from scholarfs.stamp import stamp
from scholarfs.store.known import known


def sibling(mount: Mount, key: str, name: str, *, entry: bool) -> Child | None:
    """Return the entry ``name`` of the directory of ``key``.

    ``paperswithcode`` and ``huggingface`` are listed only for a known
    match; a lookup of one tries the match once, with one request for the
    S2 arXiv ID.

    Args:
        mount: The mount.
        key: The canonical S2 paper ID.
        name: The entry name.
        entry: Whether the directory is an entry in a list view.

    Returns:
        The entry, or ``None``.
    """
    found = contents(mount, key, entry=entry).get(name)
    if found is None and name == "huggingface":
        return hfclaim(mount, s2arxiv(mount, key))
    if found is not None or name != "paperswithcode" or mount.providers is None:
        return found
    ids = (known(mount.layout, key) or {}).get("externalIds") or {}
    at = stamp(mount.store.clock())
    claim(mount.providers.matches, key, ids, partial(pwcarxiv, mount), at=at)
    return twin(mount, key).get(name)
