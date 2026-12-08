"""The error boundary of every callback (D15)."""

from errno import EIO
from types import TracebackType

from loguru import logger

from scholarfs._vendor.mfusepy import FuseOSError
from scholarfs.errors import FsError
from scholarfs.fs.journal import Journal


class Guard:
    """Turns domain errors into ``FuseOSError`` and logs every failure.

    An ``FsError`` gives its errno, and its message goes to the journal. Any
    other ``Exception`` gives ``EIO`` and is logged with its traceback.
    ``FuseOSError`` passes unchanged; ``BaseException`` is not caught.

    :ivar journal: The session log.
    :ivar path: The path of the callback.
    """

    journal: Journal
    path: str

    def __init__(self, journal: Journal, path: str | None) -> None:
        """Guard one callback.

        Args:
            journal: The session log.
            path: The path of the callback; ``None`` for a callback by handle.
        """
        self.journal = journal
        self.path = path or "(open handle)"

    def __enter__(self) -> None:
        """Enter the callback."""

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        """Convert the error that ends the callback.

        Args:
            kind: The class of the error, if any.
            error: The error, if any.
            trace: Its traceback, if any.

        Raises:
            FuseOSError: The errno of the error.
        """
        if error is None or isinstance(error, FuseOSError):
            return
        if isinstance(error, FsError):
            if error.message:
                self.journal.add(self.path, error.code, error.message)
            raise FuseOSError(error.code) from None
        if isinstance(error, Exception):
            logger.opt(exception=(kind, error, trace)).error(
                "callback failed: {}", self.path
            )
            self.journal.add(self.path, EIO, f"internal error: {type(error).__name__}")
            raise FuseOSError(EIO) from None
