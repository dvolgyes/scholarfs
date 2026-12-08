"""The ``unattributed/`` directory of a PwC dataset under a task."""

from scholarfs.names.entry import entry
from scholarfs.nodes.folder import Folder
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcbench import pwcbench
from scholarfs.nodes.pwcresult import pwcresult
from scholarfs.pwc.attribution import attribution
from scholarfs.pwc.dataset import Dataset

REASON = (
    "the rank scopes name several tasks or none, so no metric is assigned to this task"
)


def pwcunattributed(mount: Mount, dataset: Dataset) -> dict[str, Folder]:
    """Return a result directory per row whose task scope is unclear."""
    found = pwcbench(mount, dataset.task, dataset.key, dataset.where)
    return {
        entry(r["key"], r["evaluation"].get("model_name")): pwcresult(
            mount,
            r["evaluation"],
            dataset.scope
            | {"key": r["key"], "unattributed": REASON, "fetched": found.fetched},
        )
        for r in found.data["results"]
        if attribution(r["evaluation"], dataset.task) == "unclear"
    }
