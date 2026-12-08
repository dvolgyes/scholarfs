"""The removal of files in flight that no mount holds."""

import shutil

from scholarfs.state.failure import LibraryError
from scholarfs.store.layout import Layout


def sweep(layout: Layout) -> None:
    """Empty ``data/.staging/``; run only while the library lock is held.

    Scratch files and unfinished downloads belong to one mount session.

    Args:
        layout: The paths under ``data/``.

    Raises:
        LibraryError: When a link stands in place of the directory; it is
            never followed.
    """
    if layout.staging.is_symlink():
        raise LibraryError(f"{layout.staging} is a link; remove it by hand")
    if layout.staging.exists():
        shutil.rmtree(layout.staging)
