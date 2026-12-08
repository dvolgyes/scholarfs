"""The lookup of one page in ``@page/``."""

import re

from scholarfs.graph.spot import Spot
from scholarfs.nodes.chapter import chapter
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount

NUMBER = re.compile(r"[0-9]{4}")


def turn(mount: Mount, key: str, view: str, name: str) -> Folder | None:
    """Return page ``name``, such as ``0003``, which sends no request until it is listed."""
    if not NUMBER.fullmatch(name) or name == "0000":
        return None
    return chapter(mount, Spot(key, view, int(name)))
