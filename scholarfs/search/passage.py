"""One snippet hit as a flat record."""

from typing import Any


def passage(hit: dict[str, Any], paper: dict[str, Any] | None) -> dict[str, Any]:
    """Return a snippet hit joined with its resolved paper record.

    Args:
        hit: The hit: ``snippet``, ``score`` and ``paper``.
        paper: The paper's batch record, or ``None`` when unresolved.

    Returns:
        ``text``, ``section``, ``kind``, ``score``, ``corpusId``, and the
        paper's ``paperId``, ``title``, ``year`` and ``citationCount``; an
        unresolved paper keeps the title that the hit carries.
    """
    snippet = hit.get("snippet") or {}
    source = hit.get("paper") or {}
    known = paper or {}
    return {
        "text": snippet.get("text", ""),
        "section": snippet.get("section"),
        "kind": snippet.get("snippetKind"),
        "score": hit.get("score"),
        "corpusId": source.get("corpusId"),
        "paperId": known.get("paperId"),
        "title": known.get("title") or source.get("title"),
        "year": known.get("year"),
        "citationCount": known.get("citationCount"),
    }
