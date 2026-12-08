"""The cached answer of one PwC tool about one paper."""

from functools import partial
from typing import Any

from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.snap import snap
from scholarfs.pwc.snapshot import Snapshot


def pwcanswer(
    mount: Mount, key: str, name: str, tool: str, arguments: dict[str, Any]
) -> Snapshot:
    """Return the answer of ``tool``, cached as ``papers/<key>/<name>.json``.

    Args:
        mount: The mount.
        key: The PwC catalog ID.
        name: The cache name and the directory that shows the answer.
        tool: The MCP tool.
        arguments: Its arguments.

    Returns:
        The snapshot.
    """
    own = equipped(mount)
    path = own.places.paper(key) / f"{name}.json"
    fetch = partial(own.pwc.call, tool, arguments)
    return snap(
        mount,
        path,
        fetch,
        where=f"/paperswithcode.co/papers/{key}/{name}",
        ttl=mount.settings.cache.list_cache_ttl,
    )
