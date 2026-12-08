"""The domain error that carries an errno to the callback boundary (D15)."""


class FsError(Exception):
    """A failure with the errno that a callback returns.

    :ivar code: The errno.
    :ivar message: The reason, for the error log.
    """

    code: int
    message: str

    def __init__(self, code: int, message: str) -> None:
        """Create the error.

        Args:
            code: The errno.
            message: The reason, for the error log.
        """
        super().__init__(code, message)
        self.code = code
        self.message = message
