"""A replacement of a selected document, staged until it is checked."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Swap:
    """New bytes for a selected document.

    :ivar path: The mount path that the reader wrote.
    :ivar final: The selected document under ``data/papers/``.
    :ivar file: The staged bytes.
    """

    path: str
    final: Path
    file: Path

    @property
    def home(self) -> str:
        """The mount path of the canonical document."""
        return f"/papers/{self.final.parent.name}/{self.final.name}"

    @property
    def aliases(self) -> list[str]:
        """The mount paths whose cached attributes the selection makes stale."""
        return list(dict.fromkeys((self.path, self.home)))
