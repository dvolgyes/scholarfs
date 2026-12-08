"""The Markdown table of the evaluations of one paper."""

from typing import Any

from scholarfs.pwc.cells import cells


def scores(data: dict[str, Any]) -> str:
    """Return a table of model, scope, metrics, reported rank and links.

    The reported rank is the provider's ``best_rank`` of ``best_metric``;
    it is not a rank of this filesystem.
    """
    rows = [
        "# Evaluations",
        "",
        f"Coverage: {data['coverage']}; {len(data['rows'])} rows; "
        f"reported count {data.get('reported')}.",
        "",
        "| Model | Task scope | Metrics | Reported best rank | Protocol | Links |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    rows += ["| " + " | ".join(cells(row)) + " |" for row in data["rows"]]
    return "\n".join(rows) + "\n"
