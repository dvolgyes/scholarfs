"""The ``metadata.json`` of a PwC dataset."""

from scholarfs.disk.dump import dump
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcbench import pwcbench
from scholarfs.pwc.dataset import Dataset
from scholarfs.pwc.staleness import staleness

METRICS = (
    "observed: the metric directories are the metric names that the dataset's "
    "evaluations report; the MCP tools cannot list a configured metric without a score"
)


def pwcdatasetmeta(mount: Mount, dataset: Dataset) -> bytes:
    """Return the listing row, the ``get_benchmark`` description and the coverage notes.

    Reading it fetches the leaderboard pages when they are not cached.
    """
    found = pwcbench(mount, dataset.task, dataset.key, dataset.where)
    data = found.data
    return dump(
        dataset.scope
        | {
            "listing": dataset.info,
            "benchmark": data.get("benchmark"),
            "evaluation_count": data.get("evaluation_count"),
            "results": len(data["results"]),
            "pages": data["pages"],
            "coverage": data["coverage"],
            "reasons": data["reasons"],
            "metric_enumeration": METRICS,
            "fetched": found.fetched,
            "stale": staleness(found),
            "source": "mcp:list_benchmarks, mcp:get_benchmark",
        }
    )
