"""The canonical paper ID of a reference given in a gesture."""

from errno import EINVAL, ENOENT

from scholarfs.errors import FsError
from scholarfs.nodes.mount import Mount
from scholarfs.refs.reference import reference


def identify(mount: Mount, name: str, *, fetch: bool) -> str:
    """Return the canonical paper ID that the name ``name`` refers to.

    Args:
        mount: The mount.
        name: An entry name or a reference.
        fetch: Whether an unknown reference may cost one request.

    Returns:
        The canonical ID.

    Raises:
        FsError: ``EINVAL`` when ``name`` is not a reference; ``ENOENT``
            when the paper is unknown; the errno of a failed request.
    """
    ref = reference(name)
    if ref is None:
        raise FsError(EINVAL, f"{name}: not a paper reference")
    resolver = mount.resolver
    found = resolver.find(ref) if fetch else resolver.known(ref)
    if found is None:
        raise FsError(ENOENT, f"{name}: unknown paper")
    return found
