"""The jobs that ``data/jobs.json`` holds."""

import json
from pathlib import Path

from loguru import logger

from scholarfs.disk.exists import exists
from scholarfs.jobs.slot import Slot
from scholarfs.jobs.slotted import slotted


def loaded(path: Path) -> dict[str, Slot]:
    """Return the saved jobs by name; none when the file is absent or unreadable.

    The file is rebuildable, so a damaged one is replaced with a warning.
    A job keeps its reason and next attempt, and its attempts start again.

    Args:
        path: ``data/jobs.json``.

    Returns:
        The slots by job name.
    """
    if not exists(path):
        return {}
    try:
        return dict(map(slotted, json.loads(path.read_bytes())["jobs"]))
    except (ValueError, KeyError, TypeError) as exc:
        logger.warning("{} is unreadable and is rebuilt: {}", path, exc)
        return {}
