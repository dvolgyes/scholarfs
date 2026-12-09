"""Command-line interface of scholarfs."""

import sys
from importlib.metadata import version
from pathlib import Path

import click
from loguru import logger

from scholarfs.commands.credential import ENV, credential
from scholarfs.commands.places import places
from scholarfs.commands.secret import secret
from scholarfs.commands.serve import serve
from scholarfs.state.failure import LibraryError
from scholarfs.state.store import Store

LEVELS = click.Choice(
    ["TRACE", "DEBUG", "INFO", "WARNING", "ERROR"], case_sensitive=False
)
FOLDER = click.Path(file_okay=False)
OPENALEX = "OPENALEX_API_KEY"


@click.command(help="Mount a library; it detaches unless --foreground is given.")
@click.version_option(version("scholarfs"), prog_name="scholarfs")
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
    f"else {ENV} from the environment, .env.local or .env; else anonymous access.",
)
@click.option(
    "-O",
    "--openalex-api-key",
    metavar="KEY",
    help="The OpenAlex API key, for the PDFs that only its content API gives; "
    f"else {OPENALEX} from the environment, .env.local or .env. Other local "
    "users can read a value given here in the process list.",
)
@click.option(
    "-f", "--foreground", is_flag=True, help="Stay in the terminal; do not detach."
)
@click.option(
    "-l",
    "--logfile",
    type=click.Path(dir_okay=False),
    help="Also log here; a detached mount logs only here.",
)
@click.option("-L", "--loglevel", type=LEVELS, default="INFO", show_default=True)
def main(
    *,
    data: str,
    mountpoint: str,
    key_file: str | None,
    openalex_api_key: str | None,
    foreground: bool,
    logfile: str | None,
    loglevel: str,
) -> None:
    """Mount a library; it detaches unless --foreground is given.

    Args:
        data: The ``data/`` directory; created when absent.
        mountpoint: The mountpoint.
        key_file: The file that holds the S2 API key.
        openalex_api_key: The OpenAlex API key.
        foreground: Keep the mount in the terminal.
        logfile: A file that receives the log as well.
        loglevel: The least severe level logged.

    Raises:
        click.ClickException: When another process holds the library, or
            its state cannot be read.
    """
    logger.remove()
    logger.add(sys.stderr, level=loglevel.upper())
    if logfile is not None:
        logger.add(Path(logfile), level=loglevel.upper())
    root, point = places(Path(data), Path(mountpoint))
    key = credential(None if key_file is None else Path(key_file), root, Path.cwd())
    if key is None:
        logger.warning("no S2 API key: requests share the anonymous pool")
    openalex = secret(OPENALEX, openalex_api_key, Path.cwd())
    if openalex is None:
        logger.info("no OpenAlex API key: its content API is not used")
    try:
        store = Store(root)
    except LibraryError as exc:
        raise click.ClickException(str(exc)) from exc
    try:
        serve(store, point, key=key, openalex=openalex, foreground=foreground)
    finally:
        store.close()
