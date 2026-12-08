"""The ``get_paper_info`` request of one paper reference."""

from typing import Any

from scholarfs.pwc.client import Client

REPOS = 10


def fetch(client: Client, ref: str, *, urgent: bool = True) -> dict[str, Any]:
    """Return the PwC record of ``ref``, a catalog or arXiv ID, with its resources."""
    arguments = {"paper": ref, "include_resources": True, "repo_limit": REPOS}
    return client.call("get_paper_info", arguments, urgent=urgent)
