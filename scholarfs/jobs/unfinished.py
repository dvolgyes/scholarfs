"""Whether the outgoing references of a paper still need a job."""

from scholarfs.disk.exists import exists
from scholarfs.graph.coverage import COMPLETE, coverage
from scholarfs.graph.sheets import sheets
from scholarfs.graph.views import REFERENCES
from scholarfs.jobs.owed import owed
from scholarfs.store.layout import Layout


def unfinished(layout: Layout, key: str) -> bool:
    """Return whether ``<id>-references.bib`` is missing or covers partial pages.

    References that S2 does not have, by the manifest, are finished.
    """
    path = layout.file(key, "-references.bib")
    if not exists(path):
        return owed(layout, key, path)
    return coverage(sheets(layout, key, REFERENCES))["state"] != COMPLETE
