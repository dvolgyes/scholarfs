import json

from scholarfs.settings.cache import Cache
from scholarfs.settings.limits import Limits
from scholarfs.settings.model import Settings
from scholarfs.settings.net import Net, PdfFetch
from scholarfs.settings.recs import Recs


def test_defaults_are_valid() -> None:
    assert Settings().problems() == []


def test_problems_name_each_bad_value() -> None:
    bad = Settings(
        net=Net(failure_ttl=0),
        recs=Recs(recommendation_count=501),
        limits=Limits(page_size=0),
        cache=Cache(list_cache_ttl=0),
    )
    found = bad.problems()
    assert "failure_ttl must be positive" in found
    assert "recommendation_count must be 1..500" in found
    assert "page_size must be 1..1000" in found
    assert "list_cache_ttl must be positive" in found


def test_flat_uses_spec_names_and_is_json() -> None:
    out = Settings(net=Net(pdf_fetch=PdfFetch.NEVER)).flat()
    assert json.loads(json.dumps(out))["pdf_fetch"] == "never"
    assert {
        "pdf_max_bytes",
        "graph_ttl",
        "recommendation_ttl",
        "negative_timeout",
    } <= out.keys()
