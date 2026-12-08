"""The events of ``history.jsonl``, without a torn last transaction."""

import os
from pathlib import Path

from loguru import logger

from scholarfs.state.event import Event
from scholarfs.state.scan import scan


def trim(log: Path, revision: int) -> list[Event]:
    """Return the events of ``log``; cut a torn tail from the file first.

    A torn tail belongs to a transaction whose state was never written: its
    lines above ``revision``, complete ones included, are cut off, so a
    gesture is applied whole or not at all.

    Args:
        log: The ``history.jsonl`` file.
        revision: The revision of the written state.

    Returns:
        The events that remain, oldest first.
    """
    found, torn = scan(log)
    if torn:
        found = [(e, end) for e, end in found if e.revision <= revision]
        logger.warning("dropping the torn last transaction of {}", log)
        with log.open("r+b") as out:
            out.truncate(found[-1][1] if found else 0)
            os.fsync(out.fileno())
    return [e for e, _ in found]
