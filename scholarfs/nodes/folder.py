"""A directory node."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from scholarfs.nodes.blob import Blob
from scholarfs.nodes.disk import Disk
from scholarfs.nodes.link import Link

type Child = Folder | Blob | Disk | Link


@dataclass(frozen=True)
class Folder:
    """A directory whose entries are produced when it is used.

    :ivar children: Returns every entry by name; a listing calls it.
    :ivar writable: Whether a gesture can create or remove a child in it.
    :ivar find: Returns one entry by name, or ``None``; without it, a
        lookup reads ``children``.
    """

    children: Callable[[], Mapping[str, Child]] = dict
    writable: bool = False
    find: Callable[[str], Child | None] | None = None
