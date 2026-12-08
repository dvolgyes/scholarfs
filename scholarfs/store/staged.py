"""Where the scratch files of a reader directory are staged (D21)."""

from pathlib import Path

from scholarfs.store.layout import Layout


def staged(layout: Layout, folder: Path) -> Path:
    """Return the staging directory of the directory ``folder`` under ``data/``."""
    return layout.staging / folder.relative_to(layout.data)
