"""The state of a library at mount: migration, torn tail, and replay (D9)."""

from pathlib import Path

from scholarfs.disk.dump import dump
from scholarfs.disk.exists import exists
from scholarfs.disk.replace import replace
from scholarfs.state.encode import encode
from scholarfs.state.library import Library
from scholarfs.state.load import load
from scholarfs.state.trim import trim


def recover(root: Path) -> Library:
    """Return the committed state of the library under ``root``.

    Events above the written revision are replayed, and the state is then
    written again.

    Args:
        root: The ``data/`` directory, locked by the caller.

    Returns:
        The state.
    """
    path = root / "library.json"
    state = load(root)
    replayed = [
        e
        for e in trim(root / "history.jsonl", state.revision)
        if e.revision > state.revision
    ]
    for event in replayed:
        state.apply(event.change)
        state.revision = event.revision
        state.last_event_id = max(state.last_event_id, event.id)
    if replayed or not exists(path):
        replace(path, dump(encode(state)))
    return state
