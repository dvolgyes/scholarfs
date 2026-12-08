import errno
import json
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import httpx2
import pytest

from conftest import Fake, mcp
from fs_test import POINT, errno_of, names, slurp
from pwcfs_test import PAPER, Scholar, T, World, close
from scholarfs.errors import FsError
from scholarfs.fs.session import Session
from scholarfs.hf.classify import classify
from scholarfs.hf.connect import BASE, connect
from scholarfs.hf.decoded import decoded
from scholarfs.hf.encoded import encoded
from scholarfs.hf.hub import Hub as Place
from scholarfs.hf.inventory import inventory
from scholarfs.hf.nextpath import nextpath
from scholarfs.hf.page import page
from scholarfs.hf.paper import paper
from scholarfs.hf.weblink import weblink
from scholarfs.net.agent import AGENT
from scholarfs.net.api import Api
from scholarfs.net.budget import Budget
from scholarfs.net.gate import Gate
from scholarfs.net.policy import Policy
from scholarfs.nodes.assemble import assemble
from scholarfs.nodes.hfentries import hfentries
from scholarfs.nodes.hubbed import hubbed
from scholarfs.settings.model import Settings
from scholarfs.state.store import Store

SIGLIP = "2502.14786"
LEGACY = "hep-th/9901001"
ROOT = "/huggingface.co/papers"
DIR = f"{ROOT}/{SIGLIP}"
FILE = f"{DIR}/hf-{SIGLIP}"
NEXT = f"{BASE}/api/models?filter=arxiv%3A{SIGLIP}&cursor=2"
OWN = [f"google/siglip2-{i}" for i in range(4)]
RECORD = {
    "id": SIGLIP,
    "title": "SigLIP 2: Multilingual Vision-Language Encoders\n  with Improved Semantics",
    "summary": "We introduce SigLIP 2.",
    "upvotes": 140,
    "githubRepo": "https://github.com/google-research/big_vision",
    "githubStars": 3000,
    "projectPage": "javascript:alert(1)",
    "ai_summary": "SigLIP 2   improves\n vision-language encoders.",
    "ai_summary_model": "summarizer-x",
    "ai_keywords": ["vision-language", 7],
    "linkedModels": [*({"id": i} for i in OWN), {"id": "../escape"}, "bare"],
    "numTotalModels": 6,
    "linkedDatasets": None,
    "numTotalDatasets": 2,
    "linkedSpaces": [{"id": "google/demo"}],
    "numTotalSpaces": 1,
}
TEXT = (
    f"Title: SigLIP 2\n\nURL Source: https://arxiv.org/html/{SIGLIP}v1\n\n"
    "Markdown Content:\n# SigLIP 2\n"
)


class Hub:
    """A fake Hugging Face that answers paper, listing and Markdown requests."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self.papers: dict[str, Any] = {
            SIGLIP: RECORD,
            "1706.03762": {"id": "1706.03762", "title": "Attention Is All You Need"},
            "2001.00002": {"id": "2001.00003"},
            LEGACY: {"id": LEGACY, "title": "A legacy paper"},
        }
        self.models = [
            [{"id": OWN[0]}, {"id": "other/tuned-1"}],
            [{"id": "other/tuned-2"}],
        ]
        self.texts = {SIGLIP: TEXT}
        self.next = NEXT
        self.broken: set[str] = set()

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.raw_path.decode().split("?")[0]
        self.asked.append(request.url.raw_path.decode())
        if request.url.params.get("cursor", "1") in self.broken:
            return httpx2.Response(500, json={"error": "down"})
        if path.startswith("/api/papers/"):
            found = self.papers.get(unquote(path.removeprefix("/api/papers/")))
            return httpx2.Response(
                200 if found else 404, json=found or {"error": "Not Found"}
            )
        if path == "/api/models":
            return self.listing(request)
        if path in {"/api/datasets", "/api/spaces"}:
            return httpx2.Response(200, json=[])
        key = unquote(path.removeprefix("/papers/").removesuffix(".md"))
        if key in self.texts:
            return httpx2.Response(200, text=self.texts[key])
        return httpx2.Response(404, text="<html>missing</html>")

    def listing(self, request: httpx2.Request) -> httpx2.Response:
        if "cursor" in request.url.params:
            return httpx2.Response(200, json=self.models[1])
        return httpx2.Response(
            200, json=self.models[0], headers={"Link": f'<{self.next}>; rel="next"'}
        )


def api(handler: Any) -> Api:
    client = httpx2.Client(transport=httpx2.MockTransport(handler))
    return Api(BASE, client, Gate(Budget(slots=8)), policy=Policy(base=0.001))


class Worlds(World):
    """The PwC test world with a fake Hub."""

    def __init__(self, root: Path, fake: Fake) -> None:
        super().__init__(root, fake)
        self.hub = Hub()

    def open(self) -> Session:
        store = Store(self.root / "data", clock=lambda: self.now)
        mount = assemble(
            store,
            self.fake(self.scholar),
            Settings(),
            point=Path(POINT),
            pwc=mcp(self.catalog),
            hub=api(self.hub),
        )
        return Session(mount, owner=(1000, 1000), mtime=1, invalidate=lambda _: None)


@pytest.fixture
def world(tmp_path: Path, fake: Fake) -> Worlds:
    return Worlds(tmp_path, fake)


@pytest.fixture
def ops(world: Worlds) -> Iterator[Session]:
    found = world.open()
    yield found
    close(found)


def read(ops: Session, path: str) -> Any:
    return json.loads(slurp(ops, path)[0])


def text(ops: Session, path: str) -> str:
    return slurp(ops, path)[0].decode()


def test_the_root_lists_no_paper_and_sends_no_request(
    ops: Session, world: Worlds
) -> None:
    assert "huggingface.co" in names(ops, "/")
    assert names(ops, "/huggingface.co") == ["papers"]
    assert names(ops, ROOT) == []
    assert world.hub.asked == []


def test_a_paper_is_found_by_arxiv_id_and_then_listed(
    ops: Session, world: Worlds
) -> None:
    assert sorted(names(ops, DIR)) == sorted(
        f"hf-{SIGLIP}-{n}"
        for n in (
            "metadata.json",
            "links.md",
            "stats.json",
            "paper-page.md",
            "models.json",
            "datasets.json",
            "spaces.json",
            "ai-summary.md",
        )
    )
    assert world.hub.asked == [f"/api/papers/{SIGLIP}"]
    assert names(ops, ROOT) == [SIGLIP]
    names(ops, DIR)
    assert world.hub.asked == [f"/api/papers/{SIGLIP}"]


@pytest.mark.parametrize("key", ["2001.00001", "2001.00002"])
def test_a_missing_or_conflicting_paper_is_absent_and_remembered(
    ops: Session, world: Worlds, key: str
) -> None:
    assert errno_of(ops.getattr, f"{ROOT}/{key}") == errno.ENOENT
    assert errno_of(ops.getattr, f"{ROOT}/{key}") == errno.ENOENT
    assert world.hub.asked == [f"/api/papers/{key}"]
    assert names(ops, ROOT) == []
    assert hfentries(ops.mount, key) == {}


@pytest.mark.parametrize(
    "name", [f"{SIGLIP}v1", "abc", "..", "hep-th%2f9901001", "hep-th/9901001", "a%2F"]
)
def test_a_noncanonical_name_is_absent_without_a_request(
    ops: Session, world: Worlds, name: str
) -> None:
    assert errno_of(ops.getattr, f"{ROOT}/{name.replace('/', '%')}") == errno.ENOENT
    assert world.hub.asked == []


def test_a_legacy_id_is_escaped_in_names_requests_and_the_cache(
    ops: Session, world: Worlds
) -> None:
    key = encoded(LEGACY)
    assert key == "hep-th%2F9901001"
    assert f"hf-{key}-links.md" in names(ops, f"{ROOT}/{key}")
    assert world.hub.asked == [f"/api/papers/{key}"]
    links = text(ops, f"{ROOT}/{key}/hf-{key}-links.md")
    assert f"<https://huggingface.co/papers/{key}>" in links
    assert f"<https://arxiv.org/abs/{LEGACY}>" in links
    assert (ops.mount.layout.data / "providers/huggingface.co/papers" / key).is_dir()
    assert names(ops, ROOT) == [key]


def test_links_are_clickable_and_skip_unsafe_urls(ops: Session) -> None:
    links = text(ops, f"{FILE}-links.md")
    assert links.startswith(
        "# Hugging Face: SigLIP 2: Multilingual Vision-Language Encoders with Improved Semantics\n"
    )
    assert (
        "- GitHub repository: <https://github.com/google-research/big_vision>" in links
    )
    assert "javascript" not in links
    assert "## Models: 4 embedded of 6" in links
    assert "- [google/siglip2-0](<https://huggingface.co/google/siglip2-0>)" in links
    assert "escape" not in links
    assert "## Datasets: 0 embedded of 2" in links
    assert "- [google/demo](<https://huggingface.co/spaces/google/demo>)" in links
    assert f"- Complete list: `hf-{SIGLIP}-models.json`" in links


def test_the_ai_summary_is_labelled_and_apart_from_the_abstract(
    ops: Session, world: Worlds
) -> None:
    summary = text(ops, f"{FILE}-ai-summary.md")
    assert summary.startswith("# AI-generated summary: SigLIP 2:")
    assert "`summarizer-x`. It is not the paper's abstract." in summary
    assert "SigLIP 2 improves vision-language encoders." in summary
    assert "We introduce" not in summary
    assert summary.endswith("Keywords (AI-generated): vision-language\n")
    del world.hub.papers["1706.03762"]["title"]
    assert "hf-1706.03762-ai-summary.md" not in names(ops, f"{ROOT}/1706.03762")


def test_stats_count_without_ranking(ops: Session) -> None:
    found = read(ops, f"{FILE}-stats.json")
    assert (found["upvotes"], found["github_stars"]) == (140, 3000)
    assert found["reported_totals"] == {"models": 6, "datasets": 2, "spaces": 1}
    assert found["embedded"] == {"models": 4, "datasets": 0, "spaces": 1}
    assert "do not affect leaderboard ranks" in found["note"]


def test_a_finished_listing_completes_the_inventory(
    ops: Session, world: Worlds
) -> None:
    found = read(ops, f"{FILE}-models.json")
    assert (found["reported_total"], found["embedded"], found["listed"]) == (6, 4, 3)
    assert (found["count"], found["coverage"], found["reasons"]) == (6, "complete", [])
    rows = {r["id"]: r["sources"] for r in found["items"]}
    assert rows[OWN[0]] == ["paper_record", "hub_filter"]
    assert rows[OWN[1]] == ["paper_record"]
    assert rows["other/tuned-2"] == ["hub_filter"]
    assert world.hub.asked[1:] == [
        f"/api/models?filter=arxiv%3A{SIGLIP}&limit=1000",
        f"/api/models?filter=arxiv%3A{SIGLIP}&cursor=2",
    ]
    read(ops, f"{FILE}-models.json")
    assert len(world.hub.asked) == 3


def test_an_unfinished_listing_leaves_the_embedded_resources_partial(
    ops: Session, world: Worlds
) -> None:
    world.hub.broken = {"2"}
    found = read(ops, f"{FILE}-models.json")
    assert (found["reported_total"], found["count"], found["listed"]) == (6, 4, None)
    assert found["coverage"] == "partial"
    assert found["reasons"][0]["errno"] == errno.EIO
    assert found["reasons"][-1] == {
        "reason": "only the resources embedded in the paper record"
    }
    assert all(r["sources"] == ["paper_record"] for r in found["items"])


def test_a_next_link_to_another_host_fails_the_listing(
    ops: Session, world: Worlds
) -> None:
    world.hub.next = "https://example.com/api/models?cursor=2"
    found = read(ops, f"{FILE}-models.json")
    assert found["coverage"] == "partial"
    assert "outside the listing" in found["reasons"][0]["reason"]
    assert not any("example.com" in a for a in world.hub.asked)


def test_an_old_listing_is_kept_stale_when_its_refresh_fails(
    ops: Session, world: Worlds
) -> None:
    read(ops, f"{FILE}-models.json")
    world.now += timedelta(seconds=ops.mount.settings.cache.list_cache_ttl + 1)
    world.hub.broken = {"2"}
    found = read(ops, f"{FILE}-models.json")
    assert (found["count"], found["coverage"]) == (6, "complete")
    assert found["reasons"][0]["errno"] == errno.EIO


def test_metadata_shows_the_record_and_the_cached_page_class(
    ops: Session, world: Worlds
) -> None:
    found = read(ops, f"{FILE}-metadata.json")
    assert (found["state"], found["paper"]["id"], found["stale"]) == (
        "matched",
        SIGLIP,
        None,
    )
    assert found["paper_page"] == {"classification": "not fetched"}
    assert "never the shared <id>-content.md" in found["content"]
    assert text(ops, f"{FILE}-paper-page.md") == TEXT
    found = read(ops, f"{FILE}-metadata.json")["paper_page"]
    assert (found["classification"], found["edition"]) == ("full_text", "v1")
    assert world.hub.asked.count(f"/papers/{SIGLIP}.md") == 1


def test_a_paper_without_markdown_says_so(ops: Session) -> None:
    key = "1706.03762"
    found = text(ops, f"{ROOT}/{key}/hf-{key}-paper-page.md")
    assert found == f"The Hub has no Markdown for arXiv {key}.\n"
    assert read(ops, f"{ROOT}/{key}/hf-{key}-metadata.json")["paper_page"][
        "classification"
    ] == ("missing")


def test_an_old_record_is_kept_stale_when_its_refresh_fails(
    ops: Session, world: Worlds
) -> None:
    names(ops, DIR)
    world.now += timedelta(seconds=ops.mount.settings.cache.detail_cache_ttl + 1)
    world.hub.broken = {"1"}
    found = read(ops, f"{FILE}-metadata.json")
    assert (found["state"], found["stale"]["errno"]) == ("matched", errno.EIO)


def test_s2_and_pwc_papers_link_to_the_hub_after_one_lookup(
    ops: Session, world: Worlds
) -> None:
    ops.readlink("/paperid/ARXIV:1706.03762")
    target = f"{POINT}{ROOT}/1706.03762"
    assert "huggingface" not in names(ops, f"/papers/{T}")
    assert world.hub.asked == []
    assert ops.readlink(f"/papers/{T}/huggingface") == target
    assert "huggingface" in names(ops, f"/papers/{T}")
    assert "huggingface" in names(ops, PAPER)
    assert ops.readlink(f"{PAPER}/huggingface") == target
    assert world.hub.asked == ["/api/papers/1706.03762"]


def test_a_pwc_paper_finds_its_hub_link_by_lookup(ops: Session, world: Worlds) -> None:
    assert "huggingface" not in names(ops, PAPER)
    assert world.hub.asked == []
    assert ops.readlink(f"{PAPER}/huggingface") == f"{POINT}{ROOT}/1706.03762"
    assert errno_of(ops.getattr, f"{PAPER}/nothing") == errno.ENOENT
    assert world.hub.asked == ["/api/papers/1706.03762"]


def test_a_paper_without_a_hub_page_has_no_link(ops: Session, world: Worlds) -> None:
    del world.hub.papers["1706.03762"]
    ops.readlink("/paperid/ARXIV:1706.03762")
    assert errno_of(ops.getattr, f"/papers/{T}/huggingface") == errno.ENOENT
    assert errno_of(ops.getattr, f"{PAPER}/huggingface") == errno.ENOENT
    assert world.hub.asked == ["/api/papers/1706.03762"]


def test_the_hub_changes_no_board_label_or_content(ops: Session, world: Worlds) -> None:
    ops.readlink("/paperid/ARXIV:1706.03762")
    paths = [f"{PAPER}/pwc-755-evaluations.json", f"{PAPER}/pwc-755-content.md"]
    before = [slurp(ops, p)[0] for p in paths]
    listed = set(names(ops, f"/papers/{T}"))
    asked = len(world.catalog.seen), len(world.scholar.asked)
    ops.readlink(f"/papers/{T}/huggingface")
    for name in names(ops, f"{ROOT}/1706.03762"):
        slurp(ops, f"{ROOT}/1706.03762/{name}")
    assert (len(world.catalog.seen), len(world.scholar.asked)) == asked
    assert [slurp(ops, p)[0] for p in paths] == before
    assert set(names(ops, f"/papers/{T}")) == listed | {"huggingface"}


def test_control_stats_count_the_hub(ops: Session) -> None:
    names(ops, DIR)
    hosts = read(ops, "/.paperfs/stats.json")["hosts"]
    assert hosts["huggingface.co"]["requests"] == 1


def test_a_mount_without_the_hub_has_no_root_or_links(
    tmp_path: Path, fake: Fake
) -> None:
    store = Store(tmp_path / "data")
    mount = assemble(
        store,
        fake(Scholar()),
        Settings(),
        point=Path(POINT),
        pwc=mcp(World(tmp_path, fake).catalog),
    )
    ops = Session(mount, owner=(1000, 1000), mtime=1, invalidate=lambda _: None)
    try:
        assert "huggingface.co" not in names(ops, "/")
        ops.readlink("/paperid/ARXIV:1706.03762")
        assert errno_of(ops.getattr, f"/papers/{T}/huggingface") == errno.ENOENT
        assert errno_of(ops.getattr, f"{PAPER}/huggingface") == errno.ENOENT
        with pytest.raises(FsError) as err:
            hubbed(mount)
        assert err.value.code == errno.ENOENT
    finally:
        close(ops)


@pytest.mark.parametrize(
    ("name", "base"),
    [
        (SIGLIP, SIGLIP),
        ("hep-th%2F9901001", LEGACY),
        ("hep-th%2f9901001", None),
        (f"{SIGLIP}v2", None),
        ("%2E%2E", None),
        ("x" * 300, None),
    ],
)
def test_decoded_accepts_only_canonical_names(name: str, base: str | None) -> None:
    assert decoded(name) == base


def test_a_place_refuses_a_noncanonical_id(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="arXiv"):
        Place(api(Hub()), tmp_path).paper("../etc")


@pytest.mark.parametrize(
    ("value", "safe"),
    [
        ("https://a.org/x", True),
        ("http://a.org", True),
        ("javascript:x", False),
        ("https://a.org/x y", False),
        ("https://a.org/>", False),
        (None, False),
    ],
)
def test_weblink_keeps_only_plain_web_urls(value: object, safe: bool) -> None:
    assert weblink(value) == (value if safe else None)


@pytest.mark.parametrize(
    ("source", "found"),
    [
        (f"https://arxiv.org/html/{SIGLIP}v3", ("full_text", "v3")),
        (f"https://arxiv.org/html/{SIGLIP}", ("full_text", None)),
        (f"https://huggingface.co/papers/{SIGLIP}", ("page_only", None)),
        ("https://arxiv.org/html/2502.14787", ("undetermined", None)),
    ],
)
def test_classify_reads_the_url_source(
    source: str, found: tuple[str, str | None]
) -> None:
    result = classify(
        f"Title: x\n\nURL Source: {source}\n\nMarkdown Content:\n", SIGLIP
    )
    assert (result["classification"], result["edition"]) == found
    assert classify("# Old conversion\n", SIGLIP)["classification"] == "undetermined"


def test_nextpath_follows_only_the_same_listing() -> None:
    assert nextpath(NEXT, "models") == f"/api/models?filter=arxiv%3A{SIGLIP}&cursor=2"
    assert nextpath(NEXT, "spaces") is None
    assert nextpath("http://huggingface.co/api/models?c=1", "models") is None
    assert nextpath(None, "models") is None


def test_inventory_stops_at_its_page_cap() -> None:
    found = inventory(api(Hub()), SIGLIP, "models", cap=1)
    assert (found["pages"], found["coverage"]) == (1, "partial")
    assert found["reasons"] == [{"reason": "cap", "pages": 1}]


@pytest.mark.parametrize(
    ("call", "body"),
    [
        (lambda a: inventory(a, SIGLIP, "models"), {"items": []}),
        (lambda a: paper(a, SIGLIP), [1]),
        (lambda a: paper(a, SIGLIP), {"id": 7}),
        (lambda a: page(a, SIGLIP), None),
    ],
)
def test_an_unexpected_answer_is_an_io_error(call: Any, body: object) -> None:
    def answer(_: httpx2.Request) -> httpx2.Response:
        if body is None:
            return httpx2.Response(400, text="bad request")
        return httpx2.Response(200, json=body)

    with pytest.raises(FsError) as err:
        call(api(answer))
    assert err.value.code == errno.EIO


def test_connect_names_the_client_and_follows_no_redirect() -> None:
    seen: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(302, headers={"Location": "https://example.com/"})

    with pytest.raises(FsError) as err:
        connect(transport=httpx2.MockTransport(answer)).call("GET", "/api/papers/x")
    assert err.value.code == errno.EIO
    assert [(r.url.host, r.headers["User-Agent"]) for r in seen] == [
        ("huggingface.co", AGENT)
    ]


def test_a_finished_listing_below_the_reported_total_stays_partial(
    ops: Session,
) -> None:
    found = read(ops, f"{FILE}-datasets.json")
    assert (found["reported_total"], found["listed"], found["count"]) == (2, 0, 0)
    assert found["coverage"] == "partial"
    assert found["reasons"] == [
        {"reason": "the Hub listing ended with 0 of 2 reported"}
    ]
    assert read(ops, f"{FILE}-spaces.json")["coverage"] == "complete"
