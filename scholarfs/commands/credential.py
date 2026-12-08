"""Where the Semantic Scholar API key of a mount comes from."""

import os
from pathlib import Path

import click

ENV = "SEMANTIC_SCHOLAR_API_KEY"


def credential(file: Path | None, data: Path) -> str | None:
    """Return the API key; ``None`` means the shared anonymous pool.

    A key file wins over the environment. The key never comes from a flag
    value, and its file stays outside ``data/``, so it never enters the
    library or its backups.

    Args:
        file: A file whose first line is the key.
        data: The resolved ``data/`` directory.

    Returns:
        The key, or ``None`` when neither source holds one.

    Raises:
        click.BadParameter: When the file lies inside ``data/`` or holds no key.
    """
    if file is None:
        return os.environ.get(ENV) or None
    if file.resolve().is_relative_to(data):
        raise click.BadParameter(
            "the key file must lie outside the data directory",
            param_hint="--key-file",
        )
    lines = file.read_text().splitlines()
    if not lines or not lines[0].strip():
        raise click.BadParameter("the key file is empty", param_hint="--key-file")
    return lines[0].strip()
