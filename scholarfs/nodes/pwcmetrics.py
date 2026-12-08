"""The ``metrics/`` directory of a PwC dataset under a task."""

from functools import partial

from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcbench import pwcbench
from scholarfs.nodes.pwcmetric import pwcmetric
from scholarfs.pwc.attribution import attribution
from scholarfs.pwc.dataset import Dataset
from scholarfs.pwc.metricslugs import metricslugs


def pwcmetrics(mount: Mount, dataset: Dataset) -> dict[str, Folder]:
    """Return a board per metric name that a row of this task alone reports."""
    found = pwcbench(mount, dataset.task, dataset.key, dataset.where)
    names = (
        str(name)
        for r in found.data["results"]
        if attribution(r["evaluation"], dataset.task) == "own"
        for name in r["evaluation"].get("metrics") or {}
    )
    return {
        slug: Folder(partial(pwcmetric, mount, dataset, name, slug))
        for slug, name in metricslugs(names).items()
    }
