import sys
from collections.abc import Iterator
from importlib.metadata import version
from pathlib import Path

import pytest
from click.testing import CliRunner
from loguru import logger

from scholarfs.cli import main
from scholarfs.commands import serve
from scholarfs.commands.credential import ENV, credential
from scholarfs.commands.mount import OPENALEX
from scholarfs.commands.options import options
from scholarfs.fs.session import Session
from scholarfs.settings.kernel import Kernel
from scholarfs.state.store import Store


@pytest.fixture(autouse=True)
def sinks() -> Iterator[None]:
    yield
    logger.remove()
    logger.add(sys.stderr)


@pytest.fixture
def places(tmp_path: Path) -> tuple[Path, Path]:
    point = tmp_path / "point"
    point.mkdir()
    return tmp_path / "data", point


def run(*args: str | Path) -> tuple[int, str]:
    result = CliRunner().invoke(main, [str(a) for a in args])
    return result.exit_code, result.output


def test_version_matches_installed_metadata() -> None:
    result = CliRunner().invoke(main, ["--version"])
    assert result.exit_code == 0
    assert result.output == f"scholarfs, version {version('scholarfs')}\n"


def test_help_shows_no_docstring_sections() -> None:
    code, out = run("mount", "--help")
    assert code == 0
    assert "Args:" not in out
    assert "--key-file" in out


@pytest.mark.parametrize("inside", ["point-in-data", "data-in-point", "same"])
def test_neither_directory_may_hold_the_other(tmp_path: Path, inside: str) -> None:
    data = tmp_path / "data"
    point = {
        "point-in-data": data / "mnt",
        "data-in-point": tmp_path,
        "same": data,
    }[inside]
    point.mkdir(parents=True, exist_ok=True)
    code, out = run("mount", "-d", data, "-m", point)
    assert code == 2
    assert "must not hold each other" in out
    assert not (data / ".lock").exists()


def test_a_held_library_is_refused_with_its_holder(places: tuple[Path, Path]) -> None:
    data, point = places
    store = Store(data)
    try:
        code, out = run("mount", "-d", data, "-m", point)
    finally:
        store.close()
    assert code == 1
    assert "is in use by pid" in out


def test_the_log_file_receives_warnings(
    places: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(ENV, raising=False)
    monkeypatch.setattr(serve, "Bridge", lambda *args, **kwargs: None)
    data, point = places
    log = data.parent / "scholarfs.log"
    code, _ = run("-l", log, "-L", "warning", "mount", "-d", data, "-m", point)
    assert code == 0
    assert "no S2 API key" in log.read_text()


def test_a_refused_mount_releases_the_library(
    places: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*args: object, **kwargs: object) -> None:
        raise RuntimeError(1)

    monkeypatch.setattr(serve, "Bridge", refuse)
    data, point = places
    code, out = run("mount", "-d", data, "-m", point, "-f")
    assert code == 1
    assert "cannot mount at" in out
    Store(data).close()


def test_the_key_file_must_lie_outside_the_library(places: tuple[Path, Path]) -> None:
    data, point = places
    data.mkdir()
    key = data / "key"
    key.write_text("secret\n")
    code, out = run("mount", "-d", data, "-m", point, "-k", key)
    assert code == 2
    assert "outside the data directory" in out
    assert "secret" not in out


def test_a_key_file_wins_over_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(ENV, "from-env")
    key = tmp_path / "key"
    key.write_text("  from-file  \nsecond line\n")
    data = tmp_path / "data"
    (tmp_path / ".env").write_text(f"{ENV}=from-dotenv\n")
    assert credential(key, data, tmp_path) == "from-file"
    assert credential(None, data, tmp_path) == "from-env"


def test_without_a_key_file_or_environment_the_key_comes_from_dotenv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(ENV, raising=False)
    (tmp_path / ".env").write_text(f"OTHER=x\n{ENV}=from-dotenv\n")
    assert credential(None, tmp_path / "data", tmp_path) == "from-dotenv"
    (tmp_path / ".env.local").write_text(f"{ENV}=from-local\n")
    assert credential(None, tmp_path / "data", tmp_path) == "from-local"


@pytest.mark.parametrize("value", [None, ""])
def test_no_key_means_the_anonymous_pool(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str | None
) -> None:
    if value is None:
        monkeypatch.delenv(ENV, raising=False)
    else:
        monkeypatch.setenv(ENV, value)
    (tmp_path / ".env").write_text(f"OTHER=x\n{ENV}=\n")
    assert credential(None, tmp_path / "data", tmp_path) is None


@pytest.mark.parametrize("text", ["", "\n", "   \nkey\n"])
def test_an_empty_key_file_is_refused(tmp_path: Path, text: str) -> None:
    key = tmp_path / "key"
    key.write_text(text)
    point = tmp_path / "point"
    point.mkdir()
    code, out = run("mount", "-d", tmp_path / "data", "-m", point, "-k", key)
    assert code == 2
    assert "the key file is empty" in out


def test_only_the_mounting_user_reads_the_library() -> None:
    opts = options(Kernel(entry_timeout=3.0), foreground=True)
    assert opts["default_permissions"] is True
    assert "allow_other" not in opts
    assert opts["entry_timeout"] == 3.0
    assert opts["foreground"] is True


@pytest.mark.parametrize("flag", [True, False])
def test_the_openalex_key_comes_from_the_flag_or_a_dotenv_file(
    places: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch, *, flag: bool
) -> None:
    grants: list[str | None] = []

    def bridge(ops: Session, *args: object, **kwargs: object) -> None:
        content = ops.mount.pdfs.content
        grants.append(None if content is None else content.grant)

    monkeypatch.setattr(serve, "Bridge", bridge)
    monkeypatch.delenv(OPENALEX, raising=False)
    data, point = places
    monkeypatch.chdir(data.parent)
    (data.parent / ".env").write_text(f"{OPENALEX}=from-dotenv\n")
    given = ["-O", "from-flag"] if flag else []
    code, out = run("mount", "-d", data, "-m", point, *given)
    assert code == 0
    assert grants == [f"Bearer {'from-flag' if flag else 'from-dotenv'}"]
    assert "from-" not in out
