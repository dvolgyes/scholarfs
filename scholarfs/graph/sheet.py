"""One saved page of a relationship list."""

import dataclasses
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from loguru import logger

from scholarfs.disk.exists import exists


@dataclass(frozen=True)
class Sheet:
    """The edges of one page, as the provider sent them, and when.

    :ivar offset: The first edge of the page in the provider list.
    :ivar size: The page size that was asked for.
    :ivar fetched_at: The fetch time, as ``stamp`` writes it.
    :ivar items: The edges in provider order.
    :ivar next: Where the provider says the next page starts; ``None`` after the last.
    :ivar total: The total that the provider reports, if any.
    """

    offset: int
    size: int
    fetched_at: str
    items: list[dict[str, Any]]
    next: int | None = None
    total: int | None = None

    @classmethod
    def load(cls, path: Path) -> "Sheet | None":
        """Return the page saved at ``path``; ``None`` when absent or unreadable.

        A page is fetched again, so a damaged file is dropped with a warning.
        """
        if not exists(path):
            return None
        try:
            return cls(**json.loads(path.read_bytes()))
        except (ValueError, TypeError) as exc:
            logger.warning("{} is unreadable and is fetched again: {}", path, exc)
            return None

    def row(self) -> dict[str, Any]:
        """Return the JSON object that ``load`` reads back."""
        return dataclasses.asdict(self)
