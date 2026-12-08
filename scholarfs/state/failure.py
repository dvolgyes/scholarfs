"""The error that stops a mount before it serves the library."""


class LibraryError(RuntimeError):
    """The library is held by another mount, or cannot be read safely."""
