"""The rule for the name a classified entry gets."""

from errno import EINVAL

from scholarfs.errors import FsError
from scholarfs.nodes.mount import Mount
from scholarfs.refs.reference import reference


def named(mount: Mount, name: str, *, ref: str, paper: str) -> None:
    """Check that the new entry name ``name`` keeps resolving to ``paper``.

    The name is the reference that identified the paper, or begins with an
    ID of the paper; the kernel keeps the name after the gesture.

    Args:
        mount: The mount.
        name: The new entry name.
        ref: The name that identified the paper.
        paper: The canonical paper ID.

    Raises:
        FsError: ``EINVAL`` for a name that refers to no paper or to
            another one.
    """
    if name == ref:
        return
    found = reference(name)
    if found is None or mount.resolver.known(found) != paper:
        raise FsError(
            EINVAL, f"{name}: the entry name must begin with the ID of {paper}"
        )
