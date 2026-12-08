import os
from pathlib import Path

import pytest

from scholarfs.commands.secret import secret

NAME = "SCHOLARFS_TEST_SECRET"


@pytest.fixture
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.delenv(NAME, raising=False)
    return tmp_path


def write(path: Path, value: str) -> None:
    path.write_text(f"OTHER=x\n{NAME}={value}\n")


def test_each_source_wins_over_every_later_one(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write(folder / ".env", "from-env-file")
    assert secret(NAME, None, folder) == "from-env-file"
    write(folder / ".env.local", "from-local-file")
    assert secret(NAME, None, folder) == "from-local-file"
    monkeypatch.setenv(NAME, "from-environment")
    assert secret(NAME, None, folder) == "from-environment"
    assert secret(NAME, " from-flag ", folder) == "from-flag"


@pytest.mark.parametrize("blank", ["", "   "])
def test_a_blank_value_falls_through_to_the_next_source(
    folder: Path, monkeypatch: pytest.MonkeyPatch, blank: str
) -> None:
    write(folder / ".env", "from-env-file")
    write(folder / ".env.local", blank)
    monkeypatch.setenv(NAME, blank)
    assert secret(NAME, blank, folder) == "from-env-file"


def test_no_source_means_none(folder: Path) -> None:
    assert secret(NAME, None, folder) is None


def test_a_file_is_parsed_not_executed_and_the_environment_is_unchanged(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HOME_MARK", "expanded")
    canary = folder / "ran"
    (folder / ".env").write_text(
        f"{NAME}='lit ${{HOME_MARK}} $(touch {canary})'\nexport OTHER=1\n"
    )
    assert secret(NAME, None, folder) == f"lit ${{HOME_MARK}} $(touch {canary})"
    assert not canary.exists()
    assert NAME not in os.environ
    assert "OTHER" not in os.environ
