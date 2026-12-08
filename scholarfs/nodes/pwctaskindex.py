"""The ``index.tsv`` of ``tasks/``."""

from types import MappingProxyType

from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcfirst import pwcfirst
from scholarfs.pwc.tsv import tsv

FILTERS = MappingProxyType({"group_by_area": True, "visible_only": True})
HEADER = ("area", "slug", "name", "level", "paper_count", "benchmark_count")


def pwctaskindex(mount: Mount) -> bytes:
    """Return the visible task taxonomy by area, from one ``list_tasks`` call."""
    found = pwcfirst(mount, "tasks", "list_tasks", dict(FILTERS))
    groups = found.data.get("groups") or []
    rows = [t | {"area": g.get("name")} for g in groups for t in g.get("tasks") or []]
    return tsv(HEADER, rows)
