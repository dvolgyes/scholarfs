"""The callbacks that start and end a kernel session."""

from loguru import logger

from scholarfs._vendor.mfusepy import FuseCapability, FuseConfigPointer, fuse_conn_info
from scholarfs.fs.documents import Documents
from scholarfs.state.sign import sign
from scholarfs.store.sweep import sweep


class Session(Documents):  # pylint: disable=too-many-ancestors
    """Adds the start and the end of a mount to the callbacks."""

    def init_with_config(
        self, conn_info: fuse_conn_info | None, config_3: FuseConfigPointer | None
    ) -> None:
        """Ask for parallel lookups and empty the staging area.

        The daemon has detached when this runs, so it signs the lock again
        with its own process ID.

        Args:
            conn_info: The kernel connection; ``None`` when there is none.
            config_3: Unused; the mount options set it.
        """
        del config_3
        if conn_info is not None and not conn_info.enable_capability(
            FuseCapability.PARALLEL_DIROPS
        ):
            logger.warning("the kernel offers no parallel lookups")
        sign(self.mount.store.fd)
        sweep(self.mount.layout)

    def destroy(self, path: str) -> None:
        """Discard the scratch files, close the PDF connections and release the library.

        Args:
            path: Unused; always ``/``.
        """
        del path
        sweep(self.mount.layout)
        self.mount.pdfs.close()
        self.mount.store.close()
