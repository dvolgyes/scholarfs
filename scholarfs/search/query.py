"""A search named by a directory: ``<query>`` or ``<query>&limit=K``."""

import re
from dataclasses import dataclass
from errno import ENOENT
from types import MappingProxyType

from scholarfs.errors import FsError
from scholarfs.names.unescape import unescape

ROOTS = MappingProxyType(
    {
        "search": ("/graph/v1/paper/search", 1000),
        "search-title": ("/graph/v1/paper/search/match", None),
        "search-author": ("/graph/v1/author/search", 1000),
        "search-snippet": ("/graph/v1/snippet/search", 1000),
    }
)
OPTION = "&limit="
COUNT = re.compile("[1-9][0-9]*")


@dataclass(frozen=True)
class Query:
    """One search, as its directory name asks for it.

    :ivar root: The search root, a key of ``ROOTS``.
    :ivar name: The exact directory name.
    :ivar text: The query text sent upstream.
    :ivar limit: The most hits, or ``None`` for the endpoint default.
    """

    root: str
    name: str
    text: str
    limit: int | None = None

    @property
    def endpoint(self) -> str:
        """The upstream path that runs the search."""
        return ROOTS[self.root][0]

    @classmethod
    def parse(cls, root: str, name: str) -> "Query":
        """Return the search that a directory name asks for.

        Only ``%2F`` and ``%25`` are decoded. The title search accepts any
        valid limit as an upper bound; the others refuse one above their
        maximum.

        Args:
            root: The search root.
            name: The directory name.

        Returns:
            The search.

        Raises:
            FsError: ``ENOENT`` when the name is not a search.
        """
        if root not in ROOTS:
            raise FsError(ENOENT, f"{root}: not a search root")
        if not name or name.startswith("."):
            raise FsError(ENOENT, f"{root}/{name}: not a query name")
        head, sep, tail = name.rpartition(OPTION)
        text, limit = (head, tail) if sep else (name, None)
        if OPTION in text:
            raise FsError(ENOENT, f"{root}/{name}: repeated limit")
        if limit is not None and not COUNT.fullmatch(limit):
            raise FsError(ENOENT, f"{root}/{name}: limit must be a positive integer")
        most = ROOTS[root][1]
        if limit is not None and most is not None and int(limit) > most:
            raise FsError(ENOENT, f"{root}/{name}: limit above {most}")
        query = unescape(text).strip()
        if not query:
            raise FsError(ENOENT, f"{root}/{name}: empty query")
        return cls(root, name, query, None if limit is None else int(limit))
