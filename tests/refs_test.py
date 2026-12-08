import pytest

from scholarfs.refs.arxiv import arxiv
from scholarfs.refs.parse import parse

ID = "0123456789abcdef0123456789abcdef01234567"


@pytest.mark.parametrize(
    ("name", "api"),
    [
        (ID, ID),
        ("ARXIV:1706.03762", "ARXIV:1706.03762"),
        ("arxiv:1706.03762v5", "ARXIV:1706.03762"),
        ("ARXIV:hep-th/9901001", "ARXIV:hep-th/9901001"),
        ("DOI:10.18653%2Fv1%2FN18-3011", "DOI:10.18653/v1/N18-3011"),
        ("doi:10.1000%2fa%25b", "DOI:10.1000/a%b"),
        ("CorpusId:215416146", "CorpusId:215416146"),
        ("PMID:19872477", "PMID:19872477"),
        ("ACL:W12-3903", "ACL:W12-3903"),
    ],
)
def test_parse_accepts(name: str, api: str) -> None:
    assert parse(name) == api


@pytest.mark.parametrize(
    "name",
    [
        "",
        "1706.03762",
        "ARXIV:",
        "ARXIV:abc",
        "DOI:11.1/x",
        "CorpusId:x",
        "MAG:1",
        ID[:-1],
        "ACL:a b",
    ],
)
def test_parse_refuses(name: str) -> None:
    assert parse(name) is None


@pytest.mark.parametrize(
    ("value", "found"),
    [("2106.15928v2", "2106.15928"), (None, None), ("", None), ("nope", None)],
)
def test_arxiv(value: str | None, found: str | None) -> None:
    assert arxiv(value) == found
