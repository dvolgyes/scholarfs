"""The repository list of a PwC record with its coverage."""

from typing import Any


def repositories(paper: dict[str, Any]) -> dict[str, Any]:
    """Return the returned repositories, the reported total and the coverage.

    The list is ``complete`` only when it is as long as the total.
    """
    repos = paper.get("repositories") or []
    total = paper.get("code_repository_count")
    complete = isinstance(total, int) and len(repos) >= total
    return {
        "repositories": repos,
        "returned": len(repos),
        "reported_total": total,
        "coverage": "complete" if complete else "partial",
        "source": "mcp:get_paper_info(include_resources=true, repo_limit=10)",
    }
