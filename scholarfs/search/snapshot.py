"""The fixed result of one search in this mount session."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from scholarfs.search.query import Query
from scholarfs.search.row import row
from scholarfs.stamp import stamp

HEADER = ("rank", "id", "year", "citations", "title")


@dataclass(frozen=True)
class Snapshot:
    """A search, and its hits once it has run.

    :ivar query: The search.
    :ivar at: When it ran; ``None`` while pending.
    :ivar hits: The hits in provider order.
    :ivar warnings: Problems that left the result incomplete.
    :ivar error: Why it failed, or ``None``.
    :ivar code: The errno of the failure; 0 otherwise.
    :ivar failed: When a refresh of these hits last failed; ``None`` if none did.
    """

    query: Query
    at: datetime | None = None
    hits: tuple[dict[str, Any], ...] = ()
    warnings: tuple[str, ...] = ()
    error: str | None = None
    code: int = 0
    failed: datetime | None = None

    @property
    def state(self) -> str:
        """``pending``, ``error``, ``partial`` or ``ok``."""
        if self.at is None:
            return "pending"
        if self.error is not None:
            return "error"
        return "partial" if self.warnings else "ok"

    def status(self) -> dict[str, Any]:
        """Return the content of ``status.json``."""
        return {
            "state": self.state,
            "executed_at": None if self.at is None else stamp(self.at),
            "endpoint": self.query.endpoint,
            "query": self.query.text,
            "limit": self.query.limit,
            "count": len(self.hits),
            "warnings": list(self.warnings),
            "error": self.error,
        }

    def results(self) -> dict[str, Any]:
        """Return the content of ``results.json``."""
        return {
            "limit": self.query.limit,
            "count": len(self.hits),
            "endpoint": self.query.endpoint,
            "results": list(self.hits),
        }

    def tsv(self) -> str:
        """Return the content of ``results.tsv``: a header, then one row per hit."""
        lines = [HEADER, *((str(n), *row(h)) for n, h in enumerate(self.hits, 1))]
        return "".join("\t".join(cells) + "\n" for cells in lines)
