"""``POST /recommendations/v1/papers/``: papers like a labelled sample."""

from collections.abc import Sequence

from scholarfs.net.api import Api
from scholarfs.s2.advice import Advice
from scholarfs.s2.fields import LISTED
from scholarfs.s2.papers import papers

PATH = "/recommendations/v1/papers/"
MOST = 500


def recommend(
    api: Api, positive: Sequence[str], negative: Sequence[str], count: int
) -> Advice:
    """Return up to ``count`` recommendations for a labelled sample.

    S2 answers 404 when an input paper is unknown. Then one batch lookup
    finds the unknown IDs, and the request runs once more without them.
    Every request is background work: it never delays a callback.

    Args:
        api: The S2 client.
        positive: The positive sample, as S2 paper IDs.
        negative: The negative sample, as S2 paper IDs.
        count: The most papers; S2 returns at most 500.

    Returns:
        The recommendations and the dropped IDs.
    """
    params: dict[str, str | int] = {"limit": min(count, MOST), "fields": LISTED}
    dropped: frozenset[str] = frozenset()
    for attempt in range(2):
        body = {
            "positivePaperIds": [p for p in positive if p not in dropped],
            "negativePaperIds": [n for n in negative if n not in dropped],
        }
        reply = api.call("POST", PATH, params=params, body=body, urgent=False)
        if reply.status != 404 or attempt:
            break
        sample = [*positive, *negative]
        rows = papers(api, sample, urgent=False)
        dropped = frozenset(
            key for key, row in zip(sample, rows, strict=True) if row is None
        )
    return Advice(reply.items(key="recommendedPapers"), tuple(sorted(dropped)))
