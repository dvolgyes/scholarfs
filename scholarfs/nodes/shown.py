"""The entries of one page of a relationship list."""

from scholarfs.graph.linked import linked
from scholarfs.graph.sheet import Sheet
from scholarfs.graph.spot import Spot
from scholarfs.graph.views import SIDES
from scholarfs.names.entry import entry
from scholarfs.nodes.folder import Child
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount


def shown(mount: Mount, spot: Spot, sheet: Sheet | None) -> dict[str, Child]:
    """Return a link per paper of ``sheet``, with ``@next`` and ``@prev``.

    Each link targets the canonical directory of its paper. ``@next``
    exists when the provider names a further page, and ``@prev`` from
    page 2 on. Without a saved page there are no entries.

    Args:
        mount: The mount.
        spot: The page.
        sheet: Its saved content, if any.

    Returns:
        The entries by name.
    """
    found: dict[str, Child] = {}
    if sheet is None:
        return found
    state = mount.store.state
    for record in linked(sheet, SIDES[spot.view]):
        key = state.canonical(record["paperId"])
        found[entry(key, record.get("title"))] = Link(f"{mount.point}/papers/{key}")
    if sheet.next is not None:
        found["@next"] = Link(mount.point + spot.turn(1).home)
    if spot.number > 1:
        found["@prev"] = Link(mount.point + spot.turn(-1).home)
    return found
