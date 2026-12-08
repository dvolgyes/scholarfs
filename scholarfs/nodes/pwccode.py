"""The ``code.md`` of a leaderboard result."""

from typing import Any

from scholarfs.errors import FsError
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcrecord import pwcrecord
from scholarfs.pwc.codelines import codelines
from scholarfs.pwc.patterns import PWC_ID


def pwccode(mount: Mount, row: dict[str, Any]) -> bytes:
    """Return the code links of ``row``, with the repositories of its paper record.

    A paper record that cannot be fetched leaves the reported link and
    says why the paper repositories are missing.
    """
    paper = str(row.get("paper_id"))
    if not PWC_ID.fullmatch(paper):
        return codelines(row, [], "no PwC paper ID").encode()
    try:
        record = pwcrecord(mount, paper)
    except FsError as error:
        return codelines(row, [], f"unavailable: {error.message}").encode()
    repos = record.data.get("paper", {}).get("repositories") or []
    return codelines(row, repos, None).encode()
