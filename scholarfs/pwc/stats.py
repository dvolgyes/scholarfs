"""The statistics file of a PwC record."""

from typing import Any

from scholarfs.pwc.snapshot import Snapshot


def stats(snapshot: Snapshot) -> dict[str, Any]:
    """Return the reported totals of a ``get_paper_info`` snapshot.

    The totals are the provider's counts, not the lengths of the returned
    lists; a missing total stays ``None``.
    """
    paper = snapshot.data["paper"]
    repos = paper.get("repositories") or []
    official = any(r.get("is_official") is True for r in repos)
    return {
        "pwc_id": paper["id"],
        "citation_count": paper.get("citation_count"),
        "code_repository_count": paper.get("code_repository_count"),
        "official_implementation": True if official else None,
        "observed_at": snapshot.fetched,
        "source": "mcp:get_paper_info",
    }
