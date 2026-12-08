"""The entries of a PwC dataset under a task."""

from functools import partial

from scholarfs.nodes.blob import Blob
from scholarfs.nodes.folder import Child, Folder
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcdatasetmeta import pwcdatasetmeta
from scholarfs.nodes.pwcmetrics import pwcmetrics
from scholarfs.nodes.pwcunattributed import pwcunattributed
from scholarfs.pwc.dataset import Dataset
from scholarfs.pwc.datasetabout import datasetabout
from scholarfs.pwc.patterns import PWC_ID


def pwcdataset(mount: Mount, dataset: Dataset) -> dict[str, Child]:
    """Return ``metadata.json``, ``description.md``, ``metrics/`` and ``unattributed/``.

    Listing it sends no request. An introducing paper with a catalog ID
    is the ``introducing_paper`` link.
    """
    found: dict[str, Child] = {
        "metadata.json": Blob(make=partial(pwcdatasetmeta, mount, dataset)),
        "description.md": Blob(datasetabout(dataset.info).encode()),
        "metrics": Folder(partial(pwcmetrics, mount, dataset)),
        "unattributed": Folder(partial(pwcunattributed, mount, dataset)),
    }
    paper = str(dataset.info.get("introducing_paper_id"))
    if PWC_ID.fullmatch(paper):
        found["introducing_paper"] = Link(
            f"{mount.point}/paperswithcode.co/papers/{paper}"
        )
    return found
