"""The sibling files of one collection."""

from scholarfs.bib.bibliography import bibliography
from scholarfs.disk.dump import dump
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.mount import Mount
from scholarfs.state.label import Label
from scholarfs.store.known import known

BIBTEX = ".bibtex"
RECOMMENDATION = "-recommendation.json"


def sidecar(mount: Mount, name: str) -> Blob | None:
    """Return ``<collection>.bibtex`` or ``<collection>-recommendation.json``.

    The bibliography covers every positive member. Recommendations are not
    generated in this version, so the sidecar reports an empty pending result.

    Args:
        mount: The mount.
        name: The file name.

    Returns:
        The file, or ``None`` when ``name`` is neither for a collection.
    """
    state = mount.store.state
    base = name.removesuffix(BIBTEX)
    if base != name and base in state.collections:
        ids = state.collections[base].ids(Label.POSITIVE)
        text = bibliography(ids, lambda k: known(mount.layout, k))
        return Blob(text.encode())
    base = name.removesuffix(RECOMMENDATION)
    if base != name and base in state.collections:
        return Blob(dump({"collection": base, "state": "pending", "results": []}))
    return None
