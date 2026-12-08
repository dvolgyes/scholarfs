"""The files of a PwC paper directory that its record gives."""

from scholarfs.disk.dump import dump
from scholarfs.nodes.blob import Blob
from scholarfs.pwc.abstract import abstract
from scholarfs.pwc.preview import preview
from scholarfs.pwc.repositories import repositories
from scholarfs.pwc.resources import resources
from scholarfs.pwc.snapshot import Snapshot
from scholarfs.pwc.stamped import stamped
from scholarfs.pwc.stats import stats


def pwcfiles(record: Snapshot) -> dict[str, Blob]:
    """Return metadata, abstract, preview, stats, repositories and resources."""
    paper = record.data["paper"]
    name = f"pwc-{paper['id']}"
    return {
        f"{name}-metadata.json": Blob(stamped(record, "mcp:get_paper_info")),
        f"{name}-abstract.md": Blob(abstract(paper).encode()),
        f"{name}-preview.md": Blob(preview(paper).encode()),
        f"{name}-stats.json": Blob(dump(stats(record))),
        f"{name}-repositories.json": Blob(dump(repositories(paper))),
        f"{name}-resources.json": Blob(dump(resources(paper))),
    }
