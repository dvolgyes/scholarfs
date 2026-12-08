"""``GET /graph/v1/paper/{id}/references`` and ``.../citations``."""

from typing import Literal

from scholarfs.net.api import Api
from scholarfs.s2.fields import EDGE
from scholarfs.s2.lookup import lookup
from scholarfs.s2.page import Page

SIZE = 1000


def edges(
    api: Api,
    paper: str,
    kind: Literal["references", "citations"],
    *,
    offset: int = 0,
    limit: int = SIZE,
    urgent: bool = True,
) -> Page | None:
    """Return one page of a paper's references or citing papers.

    Each item holds ``citedPaper`` or ``citingPaper`` beside the citation
    contexts, intents and influence flag.

    Args:
        api: The S2 client.
        paper: The S2 paper ID.
        kind: Which direction of the citation graph.
        offset: The first item of the page.
        limit: The most items of the page.
        urgent: Whether a filesystem callback waits.

    Returns:
        The page, or ``None`` when S2 does not know the paper.
    """
    params: dict[str, str | int] = {"fields": EDGE, "offset": offset, "limit": limit}
    reply = lookup(api, ("paper", paper, kind), params, urgent=urgent)
    return None if reply is None else Page.read(reply)
