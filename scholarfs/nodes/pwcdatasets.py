"""The ``datasets/`` directory of a PwC task."""

from functools import partial
from typing import Any

from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcdataset import pwcdataset
from scholarfs.nodes.snap import snap
from scholarfs.pwc.dataset import Dataset
from scholarfs.pwc.datasetnames import datasetnames
from scholarfs.pwc.pages import pages

FILTERS = (("include_descendants", False), ("order_by", "name"))


def pwcdatasets(mount: Mount, slug: str, entity: dict[str, Any]) -> dict[str, Folder]:
    """Return a directory per dataset of the flat ``list_benchmarks`` listing of the task.

    Args:
        mount: The mount.
        slug: The task slug.
        entity: The task record.

    Returns:
        The dataset directories by name.
    """
    own, task = equipped(mount), str(entity.get("id"))
    where = f"/paperswithcode.co/tasks/{slug}/datasets"
    arguments = dict(FILTERS) | {"task": task}
    fetch = partial(pages, own.pwc, "list_benchmarks", arguments, "items")
    listing = snap(
        mount,
        own.places.entity("tasks", slug) / "datasets.json",
        fetch,
        where=where,
        ttl=mount.settings.cache.list_cache_ttl,
    )
    return {
        name: Folder(
            partial(pwcdataset, mount, Dataset(task, slug, item, f"{where}/{name}"))
        )
        for name, item in datasetnames(listing.data["rows"]).items()
    }
