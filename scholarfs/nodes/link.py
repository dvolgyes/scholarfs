"""A symlink node."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Link:
    """A symlink to a canonical directory.

    :ivar target: The absolute target under the current mountpoint.
    """

    target: str
