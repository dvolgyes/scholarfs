"""The selection of the reader's bytes as a paper document (D5)."""

from datetime import UTC, datetime
from errno import EINVAL
from pathlib import Path

from scholarfs.disk.isfile import isfile
from scholarfs.errors import FsError
from scholarfs.pdf.measure import measure
from scholarfs.stamp import stamp
from scholarfs.store.asset import Asset
from scholarfs.store.fault import fault
from scholarfs.store.install import install
from scholarfs.store.layout import Layout
from scholarfs.store.retire import retire
from scholarfs.store.shelve import shelve
from scholarfs.store.version import version


def select(layout: Layout, final: Path, file: Path, *, source: str) -> bool:
    """Make the bytes of ``file`` the selected document ``final``.

    The previous distinct bytes go to ``versions/``. Bytes that a version
    keeps leave it, so they are stored once. Nothing changes for the bytes
    already selected, or for no bytes where there was no document. The
    caller serializes the updates of one paper.

    Args:
        layout: The library paths.
        final: The selected document: ``<id>.pdf`` or ``<id>-content.md``.
        file: The new bytes.
        source: The mount path that the reader wrote.

    Returns:
        Whether the selected bytes changed.

    Raises:
        FsError: ``EINVAL`` for bytes of the wrong kind.
    """
    body = measure(file)
    held = measure(final).digest if isfile(final) else None
    if body.digest == held or (held is None and not body.size):
        return False
    if reason := fault(final, file, body):
        raise FsError(EINVAL, f"{source}: the new content {reason}")
    if held is not None:
        retire(final, held)
    install(file, final, layout.staging)
    again = version(final, body.digest)
    if isfile(again) and measure(again).digest == body.digest:
        again.unlink()
    media = "application/pdf" if final.suffix == ".pdf" else "text/markdown"
    asset = Asset("user", source, stamp(datetime.now(UTC)), media)
    shelve(layout, final, asset.entry(body.size, body.digest), held=held)
    return True
