"""A file node backed by a file under ``data/``."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Disk:
    """A stored paper file, shown under every alias of its paper.

    :ivar path: The file under ``data/papers/``.
    :ivar home: The mount path of the canonical file.
    :ivar writable: Whether the reader may replace it.
    """

    path: Path
    home: str
    writable: bool = False
