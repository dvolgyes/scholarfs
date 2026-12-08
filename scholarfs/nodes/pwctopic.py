"""The entries of a PwC task or method directory."""

from scholarfs.nodes.blob import Blob
from scholarfs.nodes.folder import Child
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcentity import pwcentity
from scholarfs.nodes.pwcextras import pwcextras
from scholarfs.nodes.pwcfeeds import pwcfeeds
from scholarfs.pwc.described import described
from scholarfs.pwc.feeds import KINDS
from scholarfs.pwc.stamped import stamped


def pwctopic(mount: Mount, kind: str, slug: str) -> dict[str, Child]:
    """Return ``metadata.json``, ``description.md``, the relationships and the seven feeds."""
    record, single = pwcentity(mount, kind, slug), KINDS[kind]
    entity = record.data[single]
    return {
        "metadata.json": Blob(stamped(record, f"mcp:get_{single}")),
        "description.md": Blob(described(entity, single).encode()),
        **pwcextras(mount, kind, entity),
        **pwcfeeds(mount, kind, slug),
    }
