"""The background jobs that one paper still needs."""

from scholarfs.jobs.kinds import DETAIL, FULLTEXT, REFERENCES
from scholarfs.jobs.owed import owed
from scholarfs.jobs.unfinished import unfinished
from scholarfs.store.layout import Layout


def wanted(layout: Layout, key: str) -> list[str]:
    """Return the jobs of ``key`` whose files are missing.

    ``detail`` saves the metadata snapshot, ``fulltext`` the S2
    full-document response, and ``references`` the pages of outgoing
    references with their bibliography. A file that S2 does not have is
    not wanted.
    """
    files = {
        DETAIL: layout.file(key, "-metadata.json"),
        FULLTEXT: layout.document(key),
    }
    found = [f"{kind}:{key}" for kind, path in files.items() if owed(layout, key, path)]
    if unfinished(layout, key):
        found.append(f"{REFERENCES}:{key}")
    return found
