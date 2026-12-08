"""The events of ``history.jsonl`` and the state of its tail."""

import json
from pathlib import Path

from scholarfs.state.event import Event
from scholarfs.state.failure import LibraryError


def scan(path: Path) -> tuple[list[tuple[Event, int]], bool]:
    """Read the log; an absent file is empty.

    Args:
        path: The ``history.jsonl`` file.

    Returns:
        Each event with the byte offset after its line, and whether the
        last line is torn: unterminated, or terminated but unreadable.

    Raises:
        LibraryError: When a line before the last one is unreadable.
    """
    try:
        parts = path.read_bytes().split(b"\n")
    except FileNotFoundError:
        return [], False
    found: list[tuple[Event, int]] = []
    end = 0
    for number, line in enumerate(parts[:-1], 1):
        try:
            event = Event.parse(json.loads(line))
        except ValueError as exc:
            if number < len(parts) - 1:
                raise LibraryError(f"{path}:{number}: {exc}") from exc
            return found, True
        end += len(line) + 1
        found.append((event, end))
    return found, bool(parts[-1])
