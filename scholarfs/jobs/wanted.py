"""The background jobs that one paper still needs."""

from scholarfs.jobs.kinds import DETAIL
from scholarfs.store.layout import Layout
from scholarfs.store.manifest import manifest


def wanted(layout: Layout, key: str) -> list[str]:
    """Return the jobs of ``key`` whose files are missing.

    A paper needs ``detail`` until its metadata snapshot is saved, unless
    S2 answered that it does not know the paper.
    """
    found = []
    assets = manifest(layout, key)["assets"]
    gone = assets.get(f"{key}-metadata.json", {}).get("state") == "unavailable"
    if not gone and not layout.file(key, "-metadata.json").exists():
        found.append(f"{DETAIL}:{key}")
    return found
