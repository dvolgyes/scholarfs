"""A paper directory kept in memory, with what it was built from."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from scholarfs.nodes.folder import Child
from scholarfs.nodes.marks import Mark
from scholarfs.state.library import Library


@dataclass(frozen=True)
class Kept:
    """The entries of one paper directory and the inputs they came from.

    :ivar state: The library state of the build; a commit replaces it.
    :ivar paths: The files and directories the entries depend on.
    :ivar marks: Their stat signatures, taken before the build.
    :ivar entries: The entries by name.
    """

    state: Library
    paths: tuple[Path, ...]
    marks: tuple[Mark, ...]
    entries: Mapping[str, Child]
