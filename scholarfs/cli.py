"""Command-line interface of scholarfs."""

from importlib.metadata import version

import click


@click.group()
@click.version_option(version("scholarfs"), prog_name="scholarfs")
def main() -> None:
    """Run the scholarfs commands."""
