"""The address of one page of a relationship list."""

from dataclasses import dataclass
from pathlib import Path

from scholarfs.store.layout import Layout


@dataclass(frozen=True)
class Spot:
    """Page ``number`` of the list ``view`` of the paper ``key``.

    :ivar key: The canonical paper ID.
    :ivar view: ``references`` or ``cited-by``.
    :ivar number: The page, from 1.
    """

    key: str
    view: str
    number: int = 1

    @property
    def top(self) -> str:
        """The mount path of the relationship directory."""
        return f"/papers/{self.key}/{self.view}"

    @property
    def home(self) -> str:
        """The mount path of the page directory."""
        return f"{self.top}/@page/{self.number:04d}"

    def path(self, layout: Layout) -> Path:
        """Return the saved page under ``data/graph/``."""
        return layout.edges(self.key, self.view) / f"{self.number:04d}.json"

    def turn(self, step: int) -> "Spot":
        """Return the page ``step`` pages away."""
        return Spot(self.key, self.view, self.number + step)
