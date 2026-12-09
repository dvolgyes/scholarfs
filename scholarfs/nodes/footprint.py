"""An estimate of the memory that a ``Path`` holds."""

from pathlib import Path

PATH = 896
CHAR = 4
PART = 48


def footprint(path: Path) -> int:
    """Return the estimated bytes of ``path``.

    A ``Path`` costs ``PATH``, ``CHAR`` for each character and ``PART`` for
    each component, since it also keeps its text in parts. ``tracemalloc``
    measurements on Python 3.12 to 3.14 set them; a ``Path`` costs most on
    3.14.
    """
    text = str(path)
    return PATH + CHAR * len(text) + PART * text.count("/")
