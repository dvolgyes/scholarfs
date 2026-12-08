"""The ``huggingface`` link of a paper directory, from the cached verdict."""

from scholarfs.hf.encoded import encoded
from scholarfs.nodes.folder import Child
from scholarfs.nodes.hfmatched import hfmatched
from scholarfs.nodes.link import Link
from scholarfs.nodes.mount import Mount


def hftwin(mount: Mount, value: object) -> dict[str, Child]:
    """Return ``{"huggingface": link}`` when the arXiv ID ``value`` has a verified Hub match.

    Never sends a request.
    """
    record = hfmatched(mount, value)
    if record is None:
        return {}
    return {
        "huggingface": Link(
            f"{mount.point}/huggingface.co/papers/{encoded(record['id'])}"
        )
    }
