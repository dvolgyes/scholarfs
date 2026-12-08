"""How long the searches of one mount session answer before they run again."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Ages:
    """The age limits of kept searches, in seconds.

    :ivar failed: Before a failed search runs again (``failure_ttl``).
    :ivar done: Before a completed search runs again (``list_cache_ttl``).
    """

    failed: float = 60.0
    done: float = 1800.0
