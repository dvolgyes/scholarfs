"""Lookup by the ID that an entry name begins with."""

from collections.abc import Mapping

from scholarfs.nodes.folder import Child


def pick(found: Mapping[str, tuple[str, Child]], name: str) -> Child | None:
    """Return the node whose ID ``name`` is, or begins with followed by `` - ``."""
    head = name.split(" - ", 1)[0]
    row = found.get(head)
    if row is None or not (name == head or name.startswith(head + " - ")):
        return None
    return row[1]
