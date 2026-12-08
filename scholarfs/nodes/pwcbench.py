"""The cached leaderboard generation of a task's dataset."""

from functools import partial

from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.snap import snap
from scholarfs.pwc.benched import benched
from scholarfs.pwc.midnight import midnight
from scholarfs.pwc.saved import saved
from scholarfs.pwc.snapshot import Snapshot


def pwcbench(mount: Mount, task: str, dataset: str, where: str) -> Snapshot:
    """Return every page of ``get_benchmark`` for ``dataset``, fetched once per UTC day.

    A partial generation is fetched again after ``failure_ttl``.

    Args:
        mount: The mount.
        task: The task catalog ID.
        dataset: The dataset catalog ID.
        where: The mount path, for the journal.

    Returns:
        The snapshot.
    """
    own, now = equipped(mount), mount.store.clock()
    path = own.places.board(task, dataset)
    old = saved(path)
    partial_ttl = mount.settings.net.failure_ttl
    ttl = (
        partial_ttl if old and old.data.get("coverage") != "complete" else midnight(now)
    )
    fetch = partial(benched, own.pwc, dataset, path, clock=mount.store.clock)
    return snap(mount, path, fetch, where=where, ttl=ttl)
