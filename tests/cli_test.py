from importlib.metadata import version

from click.testing import CliRunner

from scholarfs.cli import main


def test_version_matches_installed_metadata() -> None:
    result = CliRunner().invoke(main, ["--version"])
    assert result.exit_code == 0
    assert result.output == f"scholarfs, version {version('scholarfs')}\n"
