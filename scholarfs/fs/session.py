"""The callbacks that start and end a kernel session."""

from functools import partial

from loguru import logger

from scholarfs._vendor.mfusepy import FuseCapability, FuseConfigPointer, fuse_conn_info
from scholarfs.adopt.library import library
from scholarfs.fs.documents import Documents
from scholarfs.jobs.execute import execute
from scholarfs.jobs.needed import needed
from scholarfs.recs.refresh import refresh
from scholarfs.state.sign import sign
from scholarfs.store.sweep import sweep


class Session(Documents):  # pylint: disable=too-many-ancestors
    """Adds the start and the end of a mount to the callbacks."""

    def init_with_config(
        self, conn_info: fuse_conn_info | None, config_3: FuseConfigPointer | None
    ) -> None:
        """Ask for parallel lookups, empty the staging area and start the background work.

        The daemon has detached when this runs, so it signs the lock again
        with its own process ID. Direct edits in the paper directories are
        adopted first. Each collection gets a recommendation
        refresh, which sends no request while its result is current, and
        each positive paper gets the jobs of its missing files.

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
        library(self.mount)
        for name in self.mount.store.state.collections:
            self.mount.background.refresh.wake(name)
        self.mount.background.refresh.start(partial(refresh, self.mount))
        state = self.mount.store.state
        keys = [key for found in state.collections.values() for key in found.papers]
        self.mount.background.jobs.add(needed(self.mount.layout, state, keys))
        self.mount.background.jobs.start(partial(execute, self.mount))

    def destroy(self, path: str) -> None:
        """Stop the background work, discard the scratch files and release the library.

        The PDF connections close too.

        Args:
            path: Unused; always ``/``.
        """
        del path
        self.mount.background.refresh.stop()
        self.mount.background.jobs.stop()
        sweep(self.mount.layout)
        self.mount.pdfs.close()
        self.mount.store.close()
