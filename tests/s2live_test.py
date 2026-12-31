"""Live requests to Semantic Scholar with the API key, through a mount.

Run with ``SCHOLARFS_LIVE=1 uv run pytest tests/s2live_test.py``. Without a key
the tests fail instead of skipping, so that a weekly run cannot pass without
using it.
"""

import json
import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from live_test import T, mounted

from scholarfs.commands.credential import ENV
from scholarfs.commands.secret import secret

pytestmark = pytest.mark.skipif(
    os.environ.get("SCHOLARFS_LIVE") != "1",
    reason="sends requests to Semantic Scholar; set SCHOLARFS_LIVE=1",
)


@pytest.fixture
def point(tmp_path: Path) -> Iterator[Path]:
    """A mount with the key of the environment or of the repository's dotenv files."""
    key = secret(ENV, None, Path(__file__).parent.parent)
    if key is None:
        pytest.fail(f"no {ENV} in the environment, .env.local or .env")
    yield from mounted(tmp_path, {ENV: key})


@pytest.fixture
def refused(tmp_path: Path) -> Iterator[Path]:
    """A mount with a key that Semantic Scholar did not issue."""
    yield from mounted(tmp_path, {ENV: "not-a-key"})


def test_the_key_opens_a_paper_its_references_and_a_search(point: Path) -> None:
    paper = point / "papers" / T
    assert os.readlink(point / "paperid" / "ARXIV:1706.03762") == str(paper)
    metadata = json.loads((paper / f"{T}-metadata.json").read_text())
    assert metadata["title"] == "Attention is All you Need"
    assert len(os.listdir(paper / "references")) > 10
    found = point / "search" / "attention is all you need"
    assert any(T in name for name in os.listdir(found))


def test_a_wrong_key_is_refused_instead_of_served_anonymously(refused: Path) -> None:
    with pytest.raises(PermissionError):
        os.readlink(refused / "paperid" / "ARXIV:1706.03762")
