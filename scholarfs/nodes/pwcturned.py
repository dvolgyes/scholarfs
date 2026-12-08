"""The listing of the ``@page/`` of a PwC feed."""

from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcturn import pwcturn


def pwcturned(
    mount: Mount, kind: str, slug: str | None, name: str
) -> dict[str, Folder]:
    """Return the saved pages after the first; listing sends no request."""
    home = equipped(mount).places.feed(kind, slug, name, 1).parent
    numbers = sorted(p.stem for p in home.glob("[0-9][0-9][0-9][0-9].json"))
    found = {n: pwcturn(mount, kind, slug, name, n) for n in numbers if n != "0001"}
    return {n: page for n, page in found.items() if page is not None}
