"""The comparable value of a reported score."""

import math


def score(value: object) -> float | None:
    """Return a finite JSON number as a float; ``None`` for anything else.

    A string is not parsed, because its scale and format are not known.
    """
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if math.isfinite(value) else None
