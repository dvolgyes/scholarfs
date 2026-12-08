"""The recommendation request for one collection sample."""

from scholarfs.net.api import Api
from scholarfs.s2.advice import Advice
from scholarfs.s2.recommend import recommend
from scholarfs.state.collection import Collection
from scholarfs.state.label import Label


def ask(api: Api, found: Collection, count: int) -> Advice:
    """Return the S2 recommendations for the labelled sample of ``found``.

    Zero positives give an empty answer, and no request is sent.

    Args:
        api: The S2 client.
        found: The collection.
        count: The most candidates asked for.

    Returns:
        The candidates and the input IDs that S2 does not know.
    """
    positive = found.ids(Label.POSITIVE)
    if not positive:
        return Advice([])
    return recommend(api, positive, found.ids(Label.NEGATIVE), count)
