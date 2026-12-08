"""The ``leaderboard.md`` of one metric board."""

from typing import Any

from scholarfs.pwc.boardrow import boardrow

HEAD = (
    "| Rank | Model / harness | Score | Paper | Code |",
    "| --- | --- | --- | --- | --- |",
)


def tabled(view: dict[str, Any], rows: dict[str, dict[str, Any]]) -> str:
    """Return the board's scope, direction and coverage, its table and its unranked rows.

    Args:
        view: The ``ranking.json`` content.
        rows: The evaluations by result key.

    Returns:
        The Markdown text.
    """
    task, dataset, metric = (
        view["scope"]["task"],
        view["scope"]["dataset"],
        view["metric"]["name"],
    )
    direction = (
        view["direction"] or f"none usable ({view['direction_reported']}): not ranked"
    )
    lines = [
        f"# {dataset['name']}: {metric}",
        "",
        f"- Task: {task['slug']} (ID {task['id']}); "
        f"dataset: {dataset['slug']} (ID {dataset['id']})",
        f"- Direction: {direction}; source: {view['direction_source']}",
        f"- Coverage: {view['coverage']}; ranks final: {view['ranks_final']}",
        *(f"- Reason: {r['reason']}" for r in view["reasons"]),
        f"- Fetched: {view['fetched']}"
        + (f"; stale: {view['stale']['reason']}" if view["stale"] else ""),
        *([f"- Metric note: {view['metric_note']}"] if view.get("metric_note") else []),
        "",
        *HEAD,
        *(boardrow(view["ranks"][k], rows[k], metric) for k in view["ids"]),
        "",
        "## Unranked",
        "",
        *(
            f"- {k}: {rows[k].get('model_name')}: {reason}"
            for k, reason in view["unranked"].items()
        ),
        "",
        "Source: Papers with Code MCP `get_benchmark`; local competition ranks.",
    ]
    return "\n".join(lines) + "\n"
