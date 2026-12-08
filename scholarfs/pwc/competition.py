"""Competition ranks of scores."""


def competition(
    scored: list[tuple[float, str]], direction: str
) -> list[tuple[int, str]]:
    """Return ``(rank, key)`` in rank order: ties share a rank, the next rank skips.

    Higher is better for ``higher`` and lower for ``lower``; tied keys
    sort by key, so 0, 0, 5 lower-is-better ranks 1, 1, 3.
    """
    sign = -1 if direction == "higher" else 1
    ordered = sorted(scored, key=lambda s: (sign * s[0], s[1]))
    found: list[tuple[int, str]] = []
    for position, (value, key) in enumerate(ordered, 1):
        tied = found and ordered[position - 2][0] == value
        found.append((found[-1][0] if tied else position, key))
    return found
