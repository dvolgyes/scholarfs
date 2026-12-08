"""The background jobs that one paper still needs."""

from scholarfs.jobs.kinds import DETAIL, FULLTEXT
from scholarfs.jobs.owed import owed
from scholarfs.store.layout import Layout


def wanted(layout: Layout, key: str) -> list[str]:
    """Return the jobs of ``key`` whose files are missing.

    ``detail`` saves the metadata snapshot, and ``fulltext`` the S2
    full-document response. A file that S2 does not have is not wanted.
    """
    files = {
        DETAIL: layout.file(key, "-metadata.json"),
        FULLTEXT: layout.document(key),
    }
    return [f"{kind}:{key}" for kind, path in files.items() if owed(layout, key, path)]
