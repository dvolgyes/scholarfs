"""The pause before a retry when the provider gives no ``Retry-After``."""

import random
from collections.abc import Callable


def backoff(
    attempt: int,
    *,
    base: float = 1.0,
    cap: float = 60.0,
    uniform: Callable[[float, float], float] = random.uniform,
) -> float:
    """Return a full-jitter pause in seconds before retry ``attempt``, counted from 1."""
    return uniform(0.0, min(cap, base * 2 ** (attempt - 1)))
