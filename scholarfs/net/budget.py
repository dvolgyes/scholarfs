"""The request budget of one provider (D12)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Budget:
    """How often and how many requests one provider accepts.

    :ivar interval: The least time between two request starts, in seconds.
    :ivar slots: The most requests in flight at once.
    """

    interval: float = 0.0
    slots: int = 1
