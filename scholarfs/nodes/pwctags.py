"""The ``tasks/`` and ``methods/`` links of a PwC paper."""

from typing import Any

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount
from scholarfs.pwc.patterns import SLUG


def pwctags(mount: Mount, kind: str, tags: list[dict[str, Any]] | None) -> Folder:
    """Return a directory of links named by slug to ``/paperswithcode.co/<kind>/<slug>``.

    A tag without a well-formed slug is left out.
    """
    found = {
        tag["slug"]: Link(f"{mount.point}/paperswithcode.co/{kind}/{tag['slug']}")
        for tag in tags or []
        if SLUG.fullmatch(str(tag.get("slug")))
    }
    return Folder(lambda: found)
