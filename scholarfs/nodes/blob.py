"""A file node with its bytes in memory."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Blob:
    """A file generated from the library, a provider record or the session.

    :ivar data: The content.
    :ivar home: The mount path of the canonical file, which gives every
        alias the same inode; ``None`` for a file without aliases.
    :ivar make: Produces the content at ``open``, for a file that grows or
        has not run yet; its size reads as 0, and its handles use direct I/O.
    """

    data: bytes = b""
    home: str | None = None
    make: Callable[[], bytes] | None = None
