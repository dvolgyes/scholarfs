"""The links of the paper rows of one cached PwC answer."""

from collections.abc import Callable

from scholarfs.nodes.folder import Child
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwclinks import pwclinks
from scholarfs.pwc.snapshot import Snapshot


def pwcrows(
    mount: Mount, answer: Callable[[], Snapshot], field: str
) -> dict[str, Child]:
    """Return the links of the rows in ``field`` of the answer."""
    return pwclinks(mount, answer().data.get(field) or [])
