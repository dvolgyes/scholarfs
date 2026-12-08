"""The ``ranking.json`` of a trending-entity directory."""

from typing import Any

ALGORITHM = (
    "rank entities by their share of tagged papers in the latest 30 UTC dates "
    "divided by their share in the preceding 180; at least ten papers in each "
    "window and a lift above one; ties by catalog ID"
)


def trend(kind: str, tools: list[str]) -> dict[str, Any]:
    """Return why the chart of trending ``kind`` is unavailable.

    The MCP server exposes paper trends only. The local chart needs
    complete paper snapshots of 210 UTC dates, which only a background job
    can build, and this build has no such job.

    Args:
        kind: ``tasks`` or ``methods``.
        tools: The tools that discovery reported.

    Returns:
        The JSON object, with ``coverage`` ``unavailable``.
    """
    return {
        "view": f"/paperswithcode.co/trending-{kind}",
        "source": "derived_from_mcp",
        "algorithm": ALGORITHM,
        "coverage": "unavailable",
        "advertised_tools": tools,
        "entity_trend_tool": next(
            (t for t in tools if "trend" in t and kind[:-1] in t), None
        ),
        "missing": [
            "complete list_papers snapshots of the latest 30 UTC dates and the preceding 180",
            "the background job that builds them, one publication date at a time",
        ],
        "ids": [],
    }
