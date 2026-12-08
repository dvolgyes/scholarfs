"""The libfuse binding of a mount."""

from scholarfs._vendor.mfusepy import FUSE, fuse_fi_p


class Bridge(FUSE):  # type: ignore[misc]
    """Runs a mount, and gives each new handle its ``direct_io`` flag.

    The operations decide per handle, through ``direct``, whether reads skip
    the page cache; the other callbacks see only the handle number.
    """

    def open(self, path: bytes, fip: fuse_fi_p) -> int:
        """Open a file, then set its ``direct_io`` flag.

        Args:
            path: The file.
            fip: The libfuse file information.

        Returns:
            ``0``.
        """
        code: int = super().open(path, fip)
        fip.contents.direct_io = self.operations.direct(fip.contents.fh)
        return code

    def create(self, path: bytes, mode: int, fip: fuse_fi_p) -> int:
        """Create a file, then set its ``direct_io`` flag.

        Args:
            path: The file.
            mode: The requested mode.
            fip: The libfuse file information.

        Returns:
            ``0``.
        """
        code: int = super().create(path, mode, fip)
        fip.contents.direct_io = self.operations.direct(fip.contents.fh)
        return code
