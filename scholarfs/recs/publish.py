"""The write of one recommendation result."""

from scholarfs.disk.dump import dump
from scholarfs.disk.replace import replace
from scholarfs.recs.result import Result
from scholarfs.store.layout import Layout


def publish(layout: Layout, name: str, result: Result) -> None:
    """Replace the cached result of collection ``name`` atomically."""
    replace(layout.recommendations / f"{name}.json", dump(result.row()))
