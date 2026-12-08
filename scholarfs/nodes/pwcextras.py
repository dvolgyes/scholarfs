"""The relationships of a PwC task or method."""

from typing import Any

from scholarfs.nodes.folder import Child
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwctags import pwctags
from scholarfs.pwc.patterns import PWC_ID


def pwcextras(mount: Mount, kind: str, entity: dict[str, Any]) -> dict[str, Child]:
    """Return ``parents/`` and ``children/`` of a task, or the ``source`` paper of a method.

    A source paper without a well-formed catalog ID is left out.
    """
    if kind == "tasks":
        return {
            side: pwctags(mount, "tasks", entity.get(side))
            for side in ("parents", "children")
        }
    source = str(entity.get("source_paper_id"))
    if not PWC_ID.fullmatch(source):
        return {}
    return {"source": Link(f"{mount.point}/paperswithcode.co/papers/{source}")}
