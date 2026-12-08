"""The place of one result on a metric board."""

from typing import Any


def placement(view: dict[str, Any], row: dict[str, Any], key: str) -> dict[str, Any]:
    """Return the scope, metric, reported score, rank or reason, and upstream rank of ``key``."""
    metric = view["metric"]["name"]
    return {
        "scope": view["scope"],
        "metric": view["metric"],
        "direction": view["direction"],
        "direction_source": view["direction_source"],
        "key": key,
        "score": (row.get("metrics") or {}).get(metric),
        "rank": view["ranks"].get(key),
        "unranked": view["unranked"].get(key),
        "upstream_rank": view["upstream_ranks"].get(key),
        "fetched": view["fetched"],
    }
