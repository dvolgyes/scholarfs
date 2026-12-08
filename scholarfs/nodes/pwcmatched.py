"""The ``semantic_scholar/`` directory of a PwC paper."""

from scholarfs.nodes.folder import Child
from scholarfs.nodes.held import held
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.pwcpaired import pwcpaired


def pwcmatched(mount: Mount, key: str) -> dict[str, Child]:
    """Return the entries of the matched S2 paper, without its ``paperswithcode`` link.

    Before a match the directory is empty; ``pwc-<key>-match.json`` says why.
    """
    row = pwcpaired(mount, key)
    if row["state"] != "matched":
        return {}
    found = held(mount, row["s2"], entry=True)
    return {name: node for name, node in found.items() if name != "paperswithcode"}
