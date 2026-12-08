"""One table row of a leaderboard."""

from typing import Any


def boardrow(rank: int | None, row: dict[str, Any], metric: str) -> str:
    """Return the Markdown row: rank, model and harness, score, paper and code.

    Pipes are escaped; a row without a code link says ``code unknown``.
    """
    model = " / ".join(str(v) for v in (row.get("model_name"), row.get("harness")) if v)
    arxiv = row.get("paper_arxiv_id")
    paper = str(row.get("paper_title") or row.get("paper_id") or "")
    if arxiv:
        paper += f" ([arXiv {arxiv}](<https://arxiv.org/abs/{arxiv}>))"
    code = f"[code](<{row['code_url']}>)" if row.get("code_url") else "code unknown"
    cells = [
        "—" if rank is None else rank,
        model,
        (row.get("metrics") or {}).get(metric),
        paper,
        code,
    ]
    return "| " + " | ".join(str(c).replace("|", "\\|") for c in cells) + " |"
