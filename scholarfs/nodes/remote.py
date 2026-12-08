"""A PDF that is listed from its URL before it is saved."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Remote:
    """A remote-only PDF, saved at its first open (D5).

    Its size reads as 0 until then.

    :ivar key: The canonical paper ID.
    :ivar sources: The origin and URL of each source, in the order a
        fetch tries them.
    :ivar home: The mount path of the canonical file.
    """

    key: str
    sources: tuple[tuple[str, str], ...]
    home: str
