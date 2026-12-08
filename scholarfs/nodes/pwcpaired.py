"""The match row of a PwC paper, made when first needed."""

from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcrecord import pwcrecord
from scholarfs.pwc.matches import Row
from scholarfs.pwc.pair import pair
from scholarfs.stamp import stamp


def pwcpaired(mount: Mount, key: str) -> Row:
    """Return the match row of ``key``; an unsettled one costs at most one S2 lookup."""
    own = equipped(mount)
    record = pwcrecord(mount, key).data
    return pair(own.matches, mount.resolver, record, at=stamp(mount.store.clock()))
