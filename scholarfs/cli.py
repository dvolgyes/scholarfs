"""Command-line interface of scholarfs."""

import sys
from importlib.metadata import version
from pathlib import Path

import click
from loguru import logger

from scholarfs.commands.mount import mount

LEVELS = click.Choice(
    ["TRACE", "DEBUG", "INFO", "WARNING", "ERROR"], case_sensitive=False
)


@click.group(help="Run the scholarfs commands.")
@click.version_option(version("scholarfs"), prog_name="scholarfs")
@click.option(
    "-l",
    "--logfile",
    type=click.Path(dir_okay=False),
    help="Also log here; a detached mount logs only here.",
)
@click.option("-L", "--loglevel", type=LEVELS, default="INFO", show_default=True)
def main(logfile: str | None, loglevel: str) -> None:
    """Run the scholarfs commands.

    Args:
        logfile: A file that receives the log as well.
        loglevel: The least severe level logged.
    """
    logger.remove()
    logger.add(sys.stderr, level=loglevel.upper())
    if logfile is not None:
        logger.add(Path(logfile), level=loglevel.upper())


main.add_command(mount)
