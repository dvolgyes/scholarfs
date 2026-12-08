"""A credential from the command line, the environment or a dotenv file."""

import os
from itertools import chain
from pathlib import Path

from dotenv import dotenv_values

FILES = (".env.local", ".env")


def secret(name: str, given: str | None, folder: Path) -> str | None:
    """Return the value of ``name``; ``None`` when no source sets it.

    The first non-blank value wins: ``given`` from the command line, the
    environment, then ``.env.local`` and ``.env`` in ``folder``. A file is
    parsed, never run, without expanding ``${...}``, and the environment
    stays unchanged; a later file is read only when the earlier ones lack
    the value.
    """
    files = (dotenv_values(folder / f, interpolate=False).get(name) for f in FILES)
    found = (v.strip() for v in chain((given, os.environ.get(name)), files) if v)
    return next((v for v in found if v), None)
