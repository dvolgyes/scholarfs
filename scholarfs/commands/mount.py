"""The ``mount`` command."""

from pathlib import Path

import click
from loguru import logger

from scholarfs.commands.credential import credential
from scholarfs.commands.places import places
from scholarfs.commands.serve import serve
from scholarfs.state.failure import LibraryError
from scholarfs.state.store import Store

FOLDER = click.Path(file_okay=False)


@click.command(help="Mount a library; it detaches unless --foreground is given.")
@click.option("-d", "--data", type=FOLDER, required=True, help="The library.")
@click.option(
    "-m",
    "--mountpoint",
    type=click.Path(exists=True, file_okay=False),
    required=True,
    help="An empty directory.",
)
@click.option(
    "-k",
    "--key-file",
    type=click.Path(exists=True, dir_okay=False),
    help="A file outside the library whose first line is the S2 API key; "
    "else SEMANTIC_SCHOLAR_API_KEY.",
)
@click.option(
    "-f", "--foreground", is_flag=True, help="Stay in the terminal; do not detach."
)
def mount(data: str, mountpoint: str, key_file: str | None, foreground: bool) -> None:
    """Mount a library; it detaches unless --foreground is given.

    Args:
        data: The ``data/`` directory; created when absent.
        mountpoint: The mountpoint.
        key_file: The file that holds the S2 API key.
        foreground: Keep the mount in the terminal.

    Raises:
        click.ClickException: When another process holds the library, or
            its state cannot be read.
    """
    root, point = places(Path(data), Path(mountpoint))
    key = credential(None if key_file is None else Path(key_file), root)
    if key is None:
        logger.warning("no S2 API key: requests share the anonymous pool")
    try:
        store = Store(root)
    except LibraryError as exc:
        raise click.ClickException(str(exc)) from exc
    try:
        serve(store, point, key=key, foreground=foreground)
    finally:
        store.close()
