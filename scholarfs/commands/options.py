"""The libfuse options of a mount."""

from typing import Any

from scholarfs.settings.kernel import Kernel


def options(kernel: Kernel, *, foreground: bool) -> dict[str, Any]:
    """Return the keyword options of ``FUSE``.

    Only the mounting user reads the library: the kernel checks the modes,
    and other users are not admitted.

    Args:
        kernel: The cache timeouts.
        foreground: Keep the mount in the terminal instead of detaching.

    Returns:
        The options.
    """
    return {
        "fsname": "scholarfs",
        "foreground": foreground,
        "default_permissions": True,
        "use_ino": True,
        "auto_cache": True,
        "entry_timeout": kernel.entry_timeout,
        "attr_timeout": kernel.attr_timeout,
        "negative_timeout": kernel.negative_timeout,
    }
