"""The providers of a mount that has them."""

from errno import ENOENT

from scholarfs.errors import FsError
from scholarfs.nodes.mount import Mount
from scholarfs.nodes.providers import Providers


def equipped(mount: Mount) -> Providers:
    """Return the providers of ``mount``.

    Args:
        mount: The mount.

    Returns:
        Its providers.

    Raises:
        FsError: ``ENOENT`` when the mount has no provider roots.
    """
    if mount.providers is None:
        raise FsError(ENOENT, "the mount has no provider roots")
    return mount.providers
