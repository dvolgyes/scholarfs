"""What a download leaves for the PDF check."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Spooled:
    """A body written to a staged file.

    :ivar size: The byte count.
    :ivar digest: The SHA-256, in hexadecimal.
    :ivar head: The first bytes.
    :ivar tail: The last bytes.
    """

    size: int
    digest: str
    head: bytes
    tail: bytes
