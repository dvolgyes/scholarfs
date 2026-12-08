"""Recommendation settings."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Recs:
    """When and how many recommendations are generated; times are seconds.

    :ivar recommendation_count: Papers requested; 1 to 500.
    :ivar recommendation_debounce: Quiet time after a label change.
    :ivar recommendation_ttl: Age after which a result is refreshed.
    """

    recommendation_count: int = 100
    recommendation_debounce: float = 5.0
    recommendation_ttl: float = 86400.0
