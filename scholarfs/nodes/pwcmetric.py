"""The entries of one metric board."""

from functools import partial

from scholarfs.disk.dump import dump
from scholarfs.names.entry import entry
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcbench import pwcbench
from scholarfs.nodes.pwcresult import pwcresult
from scholarfs.pwc.boardview import boardview
from scholarfs.pwc.dataset import Dataset
from scholarfs.pwc.placement import placement
from scholarfs.pwc.tabled import tabled

FIELDS = ("direction", "direction_reported", "direction_source", "metric_note")


def pwcmetric(
    mount: Mount, dataset: Dataset, metric: str, slug: str
) -> dict[str, Child]:
    """Return the board files, the ranked results and ``unranked/`` of ``metric``.

    Every entry comes from one leaderboard generation. ``ranking.json``
    and ``leaderboard.md`` open with direct I/O, since a refresh can
    change them.

    Args:
        mount: The mount.
        dataset: The task and dataset.
        metric: The exact metric name.
        slug: Its directory name.

    Returns:
        The entries by name.
    """
    found = pwcbench(mount, dataset.task, dataset.key, dataset.where)
    view = boardview(found, dataset.scope, metric)
    rows = {r["key"]: r["evaluation"] for r in found.data["results"]}
    shown = [*view["ranks"], *view["unranked"]]
    results = {k: pwcresult(mount, rows[k], placement(view, rows[k], k)) for k in shown}
    ranked: dict[str, Child] = {
        entry(f"{rank:08d} - {k}", rows[k].get("model_name")): results[k]
        for k, rank in view["ranks"].items()
        if rank is not None
    }
    unranked = {
        entry(k, rows[k].get("model_name")): results[k] for k in view["unranked"]
    }
    metadata = {"name": metric, "metric_id": None, "slug": slug} | {
        k: view[k] for k in FIELDS
    }
    return ranked | {
        "metric.json": Blob(dump(metadata)),
        "ranking.json": Blob(make=partial(dump, view)),
        "leaderboard.md": Blob(make=partial(str.encode, tabled(view, rows))),
        "unranked": Folder(lambda: unranked),
    }
