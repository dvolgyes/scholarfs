"""The code links of one leaderboard result."""

from typing import Any


def repolines(
    reported: str | None, repos: list[dict[str, Any]], paper: object
) -> list[str]:
    """Return a line per code link, labelled by its evidence.

    The evaluation's ``reported`` link is paper-level when the paper lists
    the same repository, and a reported link of unspecified relation
    otherwise.

    Args:
        reported: The evaluation's ``code_url``.
        repos: The repositories of its paper.
        paper: The PwC paper ID.

    Returns:
        The Markdown list items.
    """
    known = [r for r in repos if r.get("url")]
    lines = []
    if reported and reported not in {r["url"] for r in known}:
        lines.append(
            f"- <{reported}>: reported code link for this result; relation unspecified"
        )
    for repo in known:
        official = " (official)" if repo.get("is_official") else ""
        same = (
            "; also the reported code link of this result"
            if repo["url"] == reported
            else ""
        )
        lines.append(
            f"- <{repo['url']}>: paper-level repository of PwC paper {paper}{official}{same}"
        )
    return lines
