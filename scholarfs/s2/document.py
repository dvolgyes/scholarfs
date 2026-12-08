"""``GET /graph/v1/paper/{id}/full-document``: extracted text."""

from typing import Any

from scholarfs.net.api import Api
from scholarfs.s2.lookup import lookup
from scholarfs.s2.record import record


def document(api: Api, paper: str, *, urgent: bool = True) -> dict[str, Any] | None:
    """Return the full-document response as S2 sends it.

    A 404 means that no redistributable text exists; it says nothing about
    the paper or a saved PDF.

    Args:
        api: The S2 client.
        paper: The S2 paper ID.
        urgent: Whether a filesystem callback waits.

    Returns:
        The response, or ``None`` when S2 has no text for the paper.
    """
    return record(lookup(api, ("paper", paper, "full-document"), {}, urgent=urgent))
