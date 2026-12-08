"""Reading ``library.json`` in the current schema."""

import json
from pathlib import Path

from scholarfs.disk.exists import exists
from scholarfs.state.decode import decode
from scholarfs.state.encode import SCHEMA
from scholarfs.state.failure import LibraryError
from scholarfs.state.library import Library
from scholarfs.state.migrate import migrate


def load(root: Path) -> Library:
    """Return the state in ``library.json``, migrated from schema 1 if needed.

    An absent file gives an empty library.

    Args:
        root: The ``data/`` directory.

    Returns:
        The state as written.

    Raises:
        LibraryError: When the schema version is unknown.
    """
    path = root / "library.json"
    raw = json.loads(path.read_bytes()) if exists(path) else {"schema_version": SCHEMA}
    version = raw.get("schema_version", 1)
    if version == 1:
        raw = migrate(root, raw)
    elif version != SCHEMA:
        raise LibraryError(f"{path}: unknown schema_version {version!r}")
    return decode(raw)
