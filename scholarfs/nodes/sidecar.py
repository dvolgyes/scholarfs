"""The sibling files of one collection."""

from scholarfs.bib.bibliography import bibliography
from scholarfs.disk.dump import dump
from scholarfs.nodes.blob import Blob
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.suggested import suggested
from scholarfs.recs.result import FRESH, STALE, Result
from scholarfs.state.label import Label
from scholarfs.store.known import known

BIBTEX = ".bibtex"
RECOMMENDATION = "-recommendation.json"
PENDING = "pending"


def sidecar(mount: Mount, name: str) -> Blob | None:
    """Return ``<collection>.bibtex`` or ``<collection>-recommendation.json``.

    The bibliography covers every positive member. The recommendation file
    shows the published order without the papers labelled since, the input
    revision, the generation time, the dropped input IDs and a status:
    ``pending`` before the first result, ``stale`` while a refresh is due.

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
    if base == name or base not in state.collections:
        return None
    result, ids = suggested(mount, base)
    revision = state.collections[base].sample_revision
    ttl = mount.settings.recs.recommendation_ttl
    status = PENDING
    if result is not None:
        status = STALE if result.due(revision, mount.store.clock(), ttl) else FRESH
    row = (result or Result()).row() | {
        "collection": base,
        "status": status,
        "ids": ids,
    }
    return Blob(dump(row))
