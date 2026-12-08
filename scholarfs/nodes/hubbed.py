"""The Hugging Face provider of a mount that has it."""

from errno import ENOENT

from scholarfs.errors import FsError
from scholarfs.hf.hub import Hub
from scholarfs.nodes.equipped import equipped
from scholarfs.nodes.mount import Mount


def hubbed(mount: Mount) -> Hub:
    """Return the Hugging Face client and cache of ``mount``.

    Args:
        mount: The mount.

    Returns:
        The Hub provider.

    Raises:
        FsError: ``ENOENT`` when the mount has no Hugging Face root.
    """
    hub = equipped(mount).hub
    if hub is None:
        raise FsError(ENOENT, "the mount has no Hugging Face root")
    return hub
