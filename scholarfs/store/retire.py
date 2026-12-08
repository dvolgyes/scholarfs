"""The move of a selected document's bytes into ``versions/``."""

import os
from pathlib import Path

from scholarfs.disk.exists import exists
from scholarfs.disk.sync import sync
from scholarfs.store.version import version


def retire(final: Path, digest: str) -> None:
    """Keep the bytes of ``final``, with SHA-256 ``digest``, in ``versions/``.

    A hard link keeps them, so ``final`` can be replaced at once; bytes
    already kept are not kept twice.
    """
    kept = version(final, digest)
    kept.parent.mkdir(exist_ok=True)
    if not exists(kept):
        os.link(final, kept)
        sync(kept.parent)
