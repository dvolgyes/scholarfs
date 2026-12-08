"""The ``code.md`` of one leaderboard result."""

from typing import Any

from scholarfs.pwc.repolines import repolines

EVIDENCE = (("source_url", "Score source"), ("hf_model_url", "Model card"))


def codelines(
    row: dict[str, Any], repos: list[dict[str, Any]], note: str | None
) -> str:
    """Return the labelled code links of a result, then its score source and model card.

    Args:
        row: The evaluation.
        repos: The repositories of its paper.
        note: Why the paper repositories are not known, if so.

    Returns:
        The Markdown text.
    """
    links = repolines(row.get("code_url"), repos, row.get("paper_id"))
    lines = [
        f"# Code: {row.get('model_name')}",
        "",
        *(links or ["No code link is known for this result."]),
        *([f"- Paper repositories: {note}"] if note else []),
        "",
        "## Evidence",
        "",
        *(f"- {label}: <{row[field]}>" for field, label in EVIDENCE if row.get(field)),
        "",
        "Source: Papers with Code MCP `get_benchmark` and `get_paper_info`.",
    ]
    return "\n".join(lines) + "\n"
