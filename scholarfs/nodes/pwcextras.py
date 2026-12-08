"""The relationships of a PwC task or method."""

from functools import partial
from typing import Any

from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcdatasets import pwcdatasets
from scholarfs.nodes.pwctags import pwctags
from scholarfs.pwc.patterns import PWC_ID


def pwcextras(mount: Mount, kind: str, entity: dict[str, Any]) -> dict[str, Child]:
    """Return the relations of a task, or the ``source`` paper of a method.

    A task has ``parents/``, ``children/`` and ``datasets/``.

    A source paper, or the datasets of a task, without a well-formed
    catalog ID are left out.
    """
    if kind == "tasks":
        found: dict[str, Child] = {
            side: pwctags(mount, "tasks", entity.get(side))
            for side in ("parents", "children")
        }
        if PWC_ID.fullmatch(str(entity.get("id"))):
            found["datasets"] = Folder(
                partial(pwcdatasets, mount, str(entity["slug"]), entity)
            )
        return found
    source = str(entity.get("source_paper_id"))
    if not PWC_ID.fullmatch(source):
        return {}
    return {"source": Link(f"{mount.point}/paperswithcode.co/papers/{source}")}
