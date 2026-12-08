"""Kernel cache timeouts."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Kernel:
    """The FUSE cache timeouts; seconds.

    :ivar entry_timeout: How long the kernel keeps a name lookup.
    :ivar attr_timeout: How long the kernel keeps attributes.
    :ivar negative_timeout: How long the kernel keeps a missing name.
    """

    entry_timeout: float = 10.0
    attr_timeout: float = 10.0
    negative_timeout: float = 1.0
