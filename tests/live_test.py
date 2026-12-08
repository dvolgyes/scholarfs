import json
import os
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

from mount_test import scholarfs, until

pytestmark = pytest.mark.skipif(
    os.environ.get("SCHOLARFS_LIVE") != "1",
    reason="sends requests to the live services; set SCHOLARFS_LIVE=1",
)

T = "204e3073870fae3d05bcbc2f6a8e263d9b72e776"  # pragma: allowlist secret


@pytest.fixture
def point(tmp_path: Path) -> Iterator[Path]:
    data, found = tmp_path / "data", tmp_path / "point"
    found.mkdir()
    proc = scholarfs("mount", "-d", data, "-m", found, "-f")
    until(lambda: os.path.ismount(found), what="the mount")
    yield found
    subprocess.run(["fusermount3", "-u", found], check=False)
    assert proc.wait(timeout=60) == 0


def test_a_catalog_paper_reads_through_the_kernel(point: Path) -> None:
    paper = point / "paperswithcode.co" / "papers" / "755"
    listed = set(os.listdir(paper))
    assert {
        "pwc-755-metadata.json",
        "pwc-755-evaluations.md",
        "semantic_scholar",
    } <= listed
    stats = json.loads((paper / "pwc-755-stats.json").read_text())
    assert stats["pwc_id"] == "755"
    assert stats["code_repository_count"] > 100
    assert (
        (paper / "pwc-755-abstract.md")
        .read_text()
        .startswith("# Attention Is All You Need")
    )
    assert "machine-translation" in os.listdir(paper / "tasks")
    assert os.readlink(paper / "tasks" / "machine-translation") == str(
        point / "paperswithcode.co" / "tasks" / "machine-translation"
    )
    related = os.listdir(paper / "related")
    assert related
    target = os.readlink(paper / "related" / related[0])
    assert target.startswith(str(point / "paperswithcode.co" / "papers") + "/")
    assert "| Model |" in (paper / "pwc-755-evaluations.md").read_text()
    assert "Attention" in (paper / "pwc-755-content.md").read_text()
    manifest = json.loads((paper / "pwc-755-manifest.json").read_text())
    assert {"record.json", "evaluations.json", "content.md"} <= set(manifest["assets"])
    with pytest.raises(FileNotFoundError):
        (point / "paperswithcode.co" / "papers" / "999999999999").stat()


def test_a_catalog_paper_and_its_s2_paper_link_each_other(point: Path) -> None:
    paper = point / "paperswithcode.co" / "papers" / "755"
    assert f"{T}-metadata.json" in os.listdir(paper / "semantic_scholar")
    row = json.loads((paper / "pwc-755-match.json").read_text())
    assert (row["state"], row["s2"]) == ("matched", T)
    assert os.readlink(point / "papers" / T / "paperswithcode") == str(paper)
    hosts = json.loads((point / ".paperfs" / "stats.json").read_text())["hosts"]
    assert hosts["paperswithcode.co"]["requests"] >= 2


def test_an_s2_paper_finds_its_catalog_record(point: Path) -> None:
    os.readlink(point / "paperid" / "ARXIV:1706.03762")
    link = point / "papers" / T / "paperswithcode"
    assert os.readlink(link) == str(point / "paperswithcode.co" / "papers" / "755")
    assert "paperswithcode" in os.listdir(point / "papers" / T)
    assert "pwc-755-stats.json" in os.listdir(link)
