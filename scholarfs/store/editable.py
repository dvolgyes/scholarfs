"""Which stored files the reader may change through the mount."""

from pathlib import Path

from scholarfs.store.layout import Layout


def editable(layout: Layout, file: Path) -> bool:
    """Return whether ``file`` is a reader file or directory that the mount may change.

    Those are the staged scratch files and the entries inside
    ``attachments/``; the ``attachments/`` directory itself is not one, so
    it cannot move.
    """
    if file.is_relative_to(layout.staging):
        return True
    if not file.is_relative_to(layout.papers):
        return False
    parts = file.relative_to(layout.papers).parts
    return len(parts) > 2 and parts[1] == "attachments"
