"""The lookup of one name in a PwC paper directory."""

from scholarfs.nodes.folder import Child
from scholarfs.nodes.hfclaim import hfclaim
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcentries import pwcentries
from scholarfs.nodes.pwcrecord import pwcrecord


def pwcsibling(mount: Mount, key: str, name: str) -> Child | None:
    """Return the entry ``name`` of the PwC paper ``key``.

    ``huggingface`` is listed only for a cached match; a lookup of it asks
    the Hub once for the record's arXiv ID.

    Args:
        mount: The mount.
        key: The PwC catalog ID.
        name: The entry name.

    Returns:
        The entry, or ``None``.
    """
    found = pwcentries(mount, key).get(name)
    if found is not None or name != "huggingface":
        return found
    return hfclaim(mount, pwcrecord(mount, key).data["paper"].get("arxiv_id"))
