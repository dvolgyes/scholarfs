"""A directory node."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from scholarfs.nodes.blob import Blob
from scholarfs.nodes.disk import Disk
from scholarfs.nodes.link import Link
from scholarfs.nodes.remote import Remote

type Child = Folder | Blob | Disk | Link | Remote


@dataclass(frozen=True)
class Folder:
    """A directory whose entries are produced when it is used.

    :ivar children: Returns every entry by name; a listing calls it.
    :ivar writable: Whether a gesture can create or remove a child in it.
    :ivar find: Returns one entry by name, or ``None``; without it, a
        lookup reads ``children``.
    :ivar disk: The stored directory that receives new files and
        directories; ``None`` where the reader cannot create them.
    :ivar paper: The canonical ID of a paper directory, which takes scratch
        files and the reader's documents; ``None`` for any other.
    """

    children: Callable[[], Mapping[str, Child]] = dict
    writable: bool = False
    find: Callable[[str], Child | None] | None = None
    disk: Path | None = None
    paper: str | None = None
