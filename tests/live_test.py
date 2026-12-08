import errno
import hashlib
import json
import os
import shutil
import subprocess
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from mount_test import scholarfs, until
from scholarfs.commands.mount import OPENALEX
from scholarfs.commands.secret import secret

pytestmark = pytest.mark.skipif(
    os.environ.get("SCHOLARFS_LIVE") != "1",
    reason="sends requests to the live services; set SCHOLARFS_LIVE=1",
)

T = "204e3073870fae3d05bcbc2f6a8e263d9b72e776"  # pragma: allowlist secret


def mounted(tmp_path: Path, extra: dict[str, str] | None = None) -> Iterator[Path]:
    data, found = tmp_path / "data", tmp_path / "point"
    found.mkdir()
    proc = scholarfs("mount", "-d", data, "-m", found, "-f", extra=extra)
    until(lambda: os.path.ismount(found), what="the mount")
    yield found
    subprocess.run(["fusermount3", "-u", found], check=False)
    assert proc.wait(timeout=60) == 0


@pytest.fixture
def point(tmp_path: Path) -> Iterator[Path]:
    """A mount without an OpenAlex key."""
    yield from mounted(tmp_path)


@pytest.fixture
def openalex() -> str:
    """The OpenAlex key of the environment or of the repository's dotenv files."""
    key = secret(OPENALEX, None, Path(__file__).parent.parent)
    if key is None:
        pytest.skip(f"no {OPENALEX}")
    return key


@pytest.fixture
def keyed(tmp_path: Path, openalex: str) -> Iterator[Path]:
    """A mount with the OpenAlex key, which it reads from its environment."""
    yield from mounted(tmp_path, {OPENALEX: openalex})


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


def test_a_task_feed_ranks_catalog_papers(point: Path) -> None:
    feed = point / "paperswithcode.co" / "tasks" / "image-classification"
    feed /= "most_cited-last_month"
    ranked = sorted(n for n in os.listdir(feed) if n[0].isdigit())
    assert ranked
    assert ranked[0].startswith("00000001 - ")
    ranking = json.loads((feed / "ranking.json").read_text())
    assert ranking["sort"] == "citation_count"
    assert ranking["scope"] == {"kind": "tasks", "entity": "image-classification"}
    assert ranking["dates"]["published_before"] > ranking["dates"]["published_after"]
    key = ranking["ids"][0]
    stats = json.loads((feed / ranked[0] / f"pwc-{key}-stats.json").read_text())
    assert stats["pwc_id"] == key
    if "@next" in os.listdir(feed):
        assert os.readlink(feed / "@next") == str(feed / "@page" / "0002")


def test_a_method_links_its_source_paper(point: Path) -> None:
    method = point / "paperswithcode.co" / "methods" / "transformer"
    metadata = json.loads((method / "metadata.json").read_text())
    assert metadata["method"]["slug"] == "transformer"
    assert os.readlink(method / "source") == str(
        point / "paperswithcode.co" / "papers" / "755"
    )
    assert (method / "description.md").read_text().startswith("# Transformer")
    assert "transformer" in os.listdir(point / "paperswithcode.co" / "methods")


def test_the_task_index_and_a_task_directory(point: Path) -> None:
    tasks = point / "paperswithcode.co" / "tasks"
    lines = (tasks / "index.tsv").read_text().splitlines()
    assert lines[0].startswith("area\tslug\tname")
    assert any("\timage-classification\t" in line for line in lines)
    children = os.listdir(tasks / "image-classification" / "children")
    assert children
    with pytest.raises(FileNotFoundError):
        (tasks / "no-such-task-at-all").stat()


def test_a_root_feed_and_the_trending_status(point: Path) -> None:
    feed = point / "paperswithcode.co" / "methods" / "newest"
    ranking = json.loads((feed / "ranking.json").read_text())
    assert ranking["scope"] == {"kind": "methods", "entity": None}
    assert len(ranking["ids"]) + len(ranking["unresolved"]) > 0
    trend = json.loads(
        (point / "paperswithcode.co" / "trending-tasks" / "ranking.json").read_text()
    )
    assert trend["coverage"] == "unavailable"
    assert "list_papers" in trend["advertised_tools"]


def test_a_task_dataset_board_ranks_results_with_paper_and_code(point: Path) -> None:
    sets = point / "paperswithcode.co" / "tasks" / "image-classification" / "datasets"
    assert "imagenet-zero-shot" in os.listdir(sets)
    dataset = sets / "imagenet-zero-shot"
    metadata = json.loads((dataset / "metadata.json").read_text())
    assert metadata["benchmark"]["slug"] == "imagenet-zero-shot"
    assert metadata["task"]["slug"] == "image-classification"
    board = dataset / "metrics" / "accuracy"
    ranking = json.loads((board / "ranking.json").read_text())
    assert ranking["direction"] == "higher"
    assert ranking["direction_source"] == "mcp_name_heuristic"
    assert ranking["ids"]
    first = sorted(n for n in os.listdir(board) if n[0].isdigit())[0]
    assert first.startswith(f"00000001 - {ranking['ids'][0]} - ")
    result = json.loads((board / first / "result.json").read_text())
    assert result["rank"] == 1
    assert result["score"] == max(
        r
        for r in (
            json.loads((board / n / "result.json").read_text())["score"]
            for n in os.listdir(board)
            if n[0].isdigit()
        )
    )
    target = os.readlink(board / first / "paper")
    assert target.startswith(str(point / "paperswithcode.co" / "papers") + "/")
    assert (board / first / "code.md").read_text().startswith("# Code: ")
    table = (board / "leaderboard.md").read_text()
    assert "| Rank | Model / harness | Score | Paper | Code |" in table


def test_a_hub_paper_reads_its_record_resources_and_markdown(point: Path) -> None:
    paper = point / "huggingface.co" / "papers" / "2502.14786"
    name = "hf-2502.14786"
    assert f"{name}-models.json" in os.listdir(paper)
    meta = json.loads((paper / f"{name}-metadata.json").read_text())
    assert (meta["state"], meta["paper"]["id"]) == ("matched", "2502.14786")
    assert "google-research/big_vision" in (paper / f"{name}-links.md").read_text()
    models = json.loads((paper / f"{name}-models.json").read_text())
    assert models["coverage"] == "complete"
    assert models["count"] >= models["reported_total"] >= 800
    assert (paper / f"{name}-paper-page.md").read_text().startswith("Title:")
    page = json.loads((paper / f"{name}-metadata.json").read_text())["paper_page"]
    assert page["classification"] == "full_text"
    assert "AI-generated" in (paper / f"{name}-ai-summary.md").read_text()
    assert os.listdir(point / "huggingface.co" / "papers") == ["2502.14786"]


def test_s2_and_catalog_papers_link_to_the_hub(point: Path) -> None:
    hub = point / "huggingface.co" / "papers" / "1706.03762"
    os.readlink(point / "paperid" / "ARXIV:1706.03762")
    assert os.readlink(point / "papers" / T / "huggingface") == str(hub)
    assert os.readlink(
        point / "paperswithcode.co" / "papers" / "755" / "huggingface"
    ) == str(hub)
    assert "huggingface" in os.listdir(point / "papers" / T)
    assert "hf-1706.03762-links.md" in os.listdir(hub)


def resolved(point: Path, ref: str) -> str:
    for wait in (0, 5, 10, 20):
        time.sleep(wait)
        try:
            return Path(os.readlink(point / "paperid" / ref)).name
        except OSError as exc:
            if exc.errno != errno.EIO:
                raise
    pytest.fail(f"{ref}: the Graph API stayed unavailable")


def fetched(tool: str, url: str, out: Path, grant: str | None = None) -> bytes | None:
    """Download ``url`` with ``curl`` or ``wget``, following redirects like the mount.

    A ``grant`` goes in an ``Authorization`` header that a private file
    holds for the run only, so the key never shows in the process list and
    does not stay in the kept test folders.
    """
    if shutil.which(tool) is None:
        pytest.skip(f"{tool} is not installed")
    cmd = {
        "curl": ["curl", "-sSfL", "--max-redirs", "5", "-o", out, url],
        "wget": ["wget", "-q", "--max-redirect=5", "-O", out, url],
    }[tool]
    conf = out.with_suffix(".conf")
    if grant is not None:
        conf.touch(mode=0o600)
        line = f"Authorization: {grant}"
        conf.write_text(line + "\n" if tool == "curl" else f"header = {line}\n")
        cmd[1:1] = ["-H", f"@{conf}"] if tool == "curl" else [f"--config={conf}"]
    try:
        done = subprocess.run(cmd, check=False, timeout=300)
    finally:
        conf.unlink(missing_ok=True)
    return out.read_bytes() if done.returncode == 0 else None


@pytest.mark.parametrize(
    "ref",
    [
        "ARXIV:1706.03762",
        "DOI:10.1038%2Fs41586-021-03819-2",
        "DOI:10.3389%2Ffnins.2018.00777",
        "DOI:10.1186%2Fs13059-014-0550-8",
    ],
)
def test_a_pdf_is_bit_identical_to_curl_and_wget(
    point: Path, tmp_path: Path, ref: str
) -> None:
    key = resolved(point, ref)
    body = (point / "papers" / key / f"{key}.pdf").read_bytes()
    manifest = tmp_path / "data" / "papers" / key / f"{key}-manifest.json"
    asset = json.loads(manifest.read_text())["assets"][f"{key}.pdf"]
    assert body.startswith(b"%PDF-")
    assert hashlib.sha256(body).hexdigest() == asset["sha256"]
    assert len(body) == asset["size_bytes"]
    for tool in ("curl", "wget"):
        assert fetched(tool, asset["source"], tmp_path / f"{tool}.pdf") == body, tool


def test_a_pdf_that_curl_cannot_get_is_refused_and_withheld(
    point: Path, tmp_path: Path
) -> None:
    key = resolved(point, "DOI:10.7554%2FeLife.05005")
    where = point / "papers" / key
    with pytest.raises(PermissionError):
        (where / f"{key}.pdf").read_bytes()
    manifest = tmp_path / "data" / "papers" / key / f"{key}-manifest.json"
    asset = json.loads(manifest.read_text())["assets"][f"{key}.pdf"]
    assert asset["state"] == "unavailable"
    listed = {p.name for p in where.iterdir()}
    assert f"{key}.pdf" not in listed
    assert asset["source"] in (where / f"{key}-pdf-unavailable.md").read_text()
    assert (where / f"{key}.pdf.url").read_text() == (
        f"[InternetShortcut]\nURL={asset['source']}\n"
    )
    got = fetched("curl", asset["source"], tmp_path / "curl.bin")
    assert got is None or not got.startswith(b"%PDF-")


@pytest.mark.parametrize(
    "ref", ["DOI:10.7554%2FeLife.05005", "DOI:10.1093%2Fnar%2Fgkab1112"]
)
def test_with_an_openalex_key_the_content_api_gives_the_pdf(
    keyed: Path, tmp_path: Path, openalex: str, ref: str
) -> None:
    key = resolved(keyed, ref)
    body = (keyed / "papers" / key / f"{key}.pdf").read_bytes()
    manifest = (tmp_path / "data" / "papers" / key / f"{key}-manifest.json").read_text()
    assert openalex not in manifest
    asset = json.loads(manifest)["assets"][f"{key}.pdf"]
    assert asset["origin"] == "openalex"
    assert asset["source"].startswith("https://content.openalex.org/works/W")
    assert body.startswith(b"%PDF-")
    assert hashlib.sha256(body).hexdigest() == asset["sha256"]
    for tool in ("curl", "wget"):
        got = fetched(
            tool, asset["source"], tmp_path / f"{tool}.pdf", f"Bearer {openalex}"
        )
        assert got == body, tool
