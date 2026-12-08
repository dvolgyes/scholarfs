"""The tasks or methods that this library has resolved."""

from functools import partial

from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwctopic import pwctopic
from scholarfs.pwc.alias import alias
from scholarfs.pwc.feeds import KINDS
from scholarfs.pwc.saved import saved


def pwcresolved(mount: Mount, kind: str) -> dict[str, Folder]:
    """Return a directory per cached record under its own slug; it sends no request.

    A record cached under a synonym is listed only by its own slug.
    """
    home = equipped(mount).places.root / kind
    found = {}
    for path in sorted(home.glob("*/record.json")):
        record = saved(path)
        entity = (record.data.get(KINDS[kind]) or {}) if record else {}
        if entity.get("slug") == path.parent.name:
            name = alias(path.parent.name, str(entity.get("id")))
            found[name] = Folder(partial(pwctopic, mount, kind, path.parent.name))
    return found
